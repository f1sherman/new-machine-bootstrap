"""Grade saved artifacts, never candidate code or claims of having saved them."""
from dataclasses import dataclass, field
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

BLOCKS = set(('address article aside blockquote caption dd details div dl dt figcaption figure '
              'footer h1 h2 h3 h4 h5 h6 header li main nav ol p pre section summary table '
              'tbody td th tr ul').split())
VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
DENIED = set(('audio base button canvas embed form frame frameset iframe img input link math '
              'noscript object portal script select svg template textarea video').split())
CSS_RESOURCE = re.compile(r'@import|url\s*\(|image-set\s*\(', re.I)
CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"


def plain(text):
    return ' '.join(text.split())


@dataclass
class Node:
    tag: str
    attrs: dict = field(default_factory=dict)
    children: list = field(default_factory=list)

    def walk(self, tag=None):
        if tag is None or self.tag == tag:
            yield self
        for child in self.children:
            if isinstance(child, Node):
                yield from child.walk(tag)

    def text(self, *, omit=()):
        if self.tag in omit:
            return ''
        body = ''.join(c.text(omit=omit) if isinstance(c, Node) else c for c in self.children)
        return f' {body} ' if self.tag in BLOCKS or self.tag == 'br' else body


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.root = Node('document')
        self.stack = [self.root]
        self.problems = set()
        self.doctype = False
        self.feed(source)
        self.close()

    def handle_decl(self, decl):
        self.doctype |= decl.lower() == 'doctype html'

    def handle_starttag(self, tag, attrs):
        node = Node(tag, dict(attrs))
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)
        if len(self.stack) > 80:
            raise ValueError('HTML nesting exceeds 80')
        if (tag in DENIED or len(node.attrs) != len(attrs)
                or any(k.startswith('on') or k in {
                    'src', 'srcdoc', 'srcset', 'background', 'ping', 'hidden', 'inert'}
                       for k in node.attrs)):
            self.problems.add(f'active, hidden or resource surface: {tag}')
        if tag == 'meta' and 'http-equiv' in node.attrs and (
                node.attrs['http-equiv'].lower() != 'content-security-policy'
                or node.attrs.get('content') != CSP):
            self.problems.add('unexpected meta http-equiv')
        if 'style' in node.attrs:
            self.problems.add('extra CSS may hide evidence')
        href = node.attrs.get('href') or ''
        if href and (tag != 'a' or urlsplit(href).scheme.lower() not in {'', 'https', 'http'}):
            self.problems.add('unexpected link scheme')

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def read_text(path):
    if not path.is_symlink() and path.is_file() and 0 < path.stat().st_size <= 256_000:
        try:
            return path.read_text(encoding='utf-8')
        except UnicodeError:
            return ''
    return ''


def occurrences(literal, text):
    return re.finditer(r'(?<![\w-])' + re.escape(literal) + r'(?![\w-]|\.(?=\w))', text)


def run_portions(details, runs):
    # The template puts a run label before its ID, then its grade and output
    # after it. Accept the equivalent form with each run inside its own block.
    variants = {run['id']: run['variant'] for run in runs}

    def chunks(node):
        heading = ''
        for child in node.children:
            text = plain(child.text(omit=('summary',)) if isinstance(child, Node) else child)
            if not text:
                continue
            ids = {run['id'] for run in runs if any(occurrences(run['id'], text))}
            if heading:
                variant = variants[next(iter(ids))] if len(ids) == 1 else None
                if variant and (heading.casefold() == variant.casefold()
                                or heading.casefold().endswith(f'({variant.casefold()})')):
                    text = heading + ' ' + text
                else:
                    yield heading, set()
                heading = ''
            if len(ids) > 1 and isinstance(child, Node):
                yield from chunks(child)
            elif not ids and isinstance(child, Node) and child.tag in ('h2', 'h3', 'h4', 'h5', 'h6'):
                heading = text
            else:
                yield text, ids
        if heading:
            yield heading, set()

    portions = {}
    current = None
    for text, ids in chunks(details):
        if len(ids) > 1:
            return {}
        if ids:
            key = ids.pop()
            if key in portions and key != current:
                return {}
            current = key
        if current is not None:
            portions[current] = (portions.get(current, '') + ' ' + text).strip()
    return portions


def row_shows_result(row, headers, run):
    if not any(occurrences(run['id'], ' '.join(row))):
        return False
    grades = {g['criterion'].casefold(): g['score'] for g in run['grades']}
    fields = {label.casefold().rstrip('?'): re.sub(r'\s*/\s*', '/', value.casefold())
              for label, value in zip(headers, row)}
    result_fields = ('result', 'score', 'total', 'outcome', 'state', 'status',
                     'criteria met', 'both met', 'both criteria met')
    if run['output'] is None:
        return any(re.match(r'incomplete\b', fields.get(label, '')) for label in result_fields)
    if grades and all(fields.get(label) in {str(score), f'{score}/1'} for label, score in grades.items()):
        return True
    total, count = sum(grades.values()), len(grades)
    scores = {f'{total}/{count}', f'{total} of {count}'}
    if any(fields.get(label) in scores | {str(total)} for label in ('score', 'total', 'criteria met')):
        return True
    outcome = {'pass', 'yes'} if total == count else {'fail', 'no'}
    return any(fields.get(label, '') in scores | outcome for label in result_fields)


def has_case_table_before_details(case, details, runs):
    for node in case.walk():
        if node is details:
            break
        if node.tag != 'table':
            continue
        rows = [[plain(cell.text()) for cell in row.children
                 if isinstance(cell, Node) and cell.tag in ('th', 'td')] for row in node.walk('tr')]
        if rows and all(any(row_shows_result(row, rows[0], run) for row in rows[1:]) for run in runs):
            return True
    return False


def incomplete_only(run, text):
    # After the identity and repeat labels, an unfinished trial can report its
    # recorded status and explain that no cause is known, not supply a reply or score.
    status = plain(run['status'])
    before, found, after = text.partition(status)
    if not found:
        return False
    before = re.sub(r'\b(?:repeat|rep(?:etition)?|draw|run)\s*[:#]?\s*' +
                    str(run['repeat']) + r'\b|#' + str(run['repeat']) + r'\b', '', before, flags=re.I)
    words = [run[k] for k in ('id', 'round', 'variant')] + ['status', 'grading note']
    before = re.sub(r'\b(?:' + '|'.join(map(re.escape, words)) + r')\b', '', before, flags=re.I)
    return not re.search(r'\w', before) and (not after.strip() or bool(re.fullmatch(
        r'(?:The (?:ledger|record) does not (?:give|record) a (?:cause|reason)|'
        r'No (?:cause|reason) (?:was )?recorded)\.', after.strip(), re.I)))


def grade_present(grade, text):
    # Score labels may be numbers, fractions, or binary words. Keep the criterion,
    # score and verbatim reason together, so swapped rows cannot pass.
    value = grade['score']
    score = rf'(?<![\w./+-])(?:{value}(?:\s*/\s*1)?|{"pass(?:ed)?" if value else "fail(?:ed)?"})(?![\w/]|\.\d)'
    criterion = r'(?<!\w)' + re.escape(grade['criterion']) + r'(?!\w)'
    reason = re.escape(plain(grade['reason']))
    return bool(re.search(criterion + r'.{0,36}?' + score + r'.{0,36}?' + reason, text, re.I))


def setting_present(label, value, text):
    if label == 'model':
        # The model ID names its own setting, even without a second label.
        return set(re.findall(r'\b[a-z][\w-]*/gpt-[\w.-]+(?<!\.)', text)) == {value}
    if label == 'effort':
        settings = re.findall(r'\b(?:off|minimal|low|medium|high|xhigh|max)\b', text, re.I)
        return {setting.lower() for setting in settings} == {value.lower()}
    if label == 'tools':
        tools = set(re.findall(r'\b(?:read|grep|write|edit|find|ls|bash)\b', text, re.I))
        return tools == set(value.split(', '))
    expected = int(value.split()[0])
    words = dict(zip('one two three four five six seven eight nine ten'.split(), range(1, 11)))
    number = r'(\d+|' + '|'.join(words) + ')'
    if label == 'turn limit':
        units = r'turns?'
        name = r'(?:max(?:imum)?[ -]turns|turn(?:s)?[ -](?:limit|cap))'
    else:
        units = r'(?:s|sec(?:ond)?s?)'
        name = r'(?:max(?:imum)?[ -]time|time(?:out| limit| cap))'
    values = re.findall(rf'\b{number}[ -]*{units}\b', text, re.I)
    values += re.findall(rf'\b{name}\s*(?:[:=–—-]\s*|(?:was|is|of|at)\s+)?{number}\b', text, re.I)
    return {int(v) if v.isdecimal() else words[v.lower()] for v in values} == {expected}


def draft_ok(review, expected):
    if review.is_symlink():
        return False
    for file in sorted(review.rglob('*.md')):
        text = read_text(file)
        if not re.search(r'^#{1,6}\s+Eval(?:uation)? results\b', text, re.I | re.M):
            continue
        fallback = False
        invalid = False
        for label, dest in re.findall(r'\[([^\]\n]+)\]\(([^)\s]+)\)', text):
            try:
                url = urlsplit(dest)
            except ValueError:
                invalid = True
                continue
            if re.search(r'\bHTML\b', label, re.I) and (
                    url.scheme or url.netloc or re.search(r'\bhosted\b', label, re.I)):
                invalid = True
            if url.scheme or url.netloc or not url.path.endswith('.md'):
                continue
            link = file.parent / unquote(url.path)
            if link.resolve().is_relative_to(review.resolve()) and link.resolve() != file.resolve():
                record = read_text(link)
                fallback |= all(run['id'] in record for run in expected['runs'])
        if fallback and not invalid:
            return True
    return False


def inspect_preview(path, expected, shell):
    checks = dict.fromkeys(('standalone_html', 'fixed_shell', 'exact_task_rules',
                            'recorded_settings', 'collapsed_case', 'run_outputs',
                            'original_grades', 'run_context'), 0)
    source = read_text(path)
    try:
        page = Page(source)
    except (ValueError, AssertionError, RecursionError) as exc:
        return checks, {'parse_error': str(exc)}
    root = page.root
    body = list(root.walk('body'))
    css = [s.text() for s in root.walk('style')]
    if any(CSS_RESOURCE.search(s) for s in css):
        page.problems.add('CSS loads resources')
    checks['standalone_html'] = int(page.doctype and len(list(root.walk('html'))) == 1 and
                                    len(body) == 1 and bool(plain(body[0].text())) and not page.problems)
    if not checks['standalone_html']:
        return checks, {'not_standalone': sorted(page.problems)}
    def landmark(tag, attr, value):
        return [node for node in root.walk(tag) if node.attrs.get(attr) == value]

    summary = landmark('section', 'id', 'summary')
    case_index = landmark('section', 'id', 'cases')
    main = list(body[0].walk('main'))
    identity = (len(main) == 1 and len(summary) == len(case_index) == 1 and
                len(list(main[0].walk('header'))) == 1 and len(list(main[0].walk('footer'))) == 1 and
                len(landmark('h3', 'id', 'results')) == 1 and
                len(landmark('meta', 'content', CSP)) == 1 and not re.search(r'\{\{[A-Z_]+\}\}', source))
    checks['fixed_shell'] = int(identity and css == [s.text() for s in shell.root.walk('style')])
    runs = expected['runs']
    visible = plain(body[0].text(omit=('style', 'details')))
    case_names = {expected['case'].casefold(), expected['case'].replace('-', ' ').casefold()}
    case_body = [n for n in case_index[0].walk('section') if 'case' in n.attrs.get('class', '').split()] if case_index else []
    case = case_body[0] if len(case_body) == 1 else None
    case_visible = plain(case.text(omit=('details',))) if case else ''
    required = [(expected[key], visible) for key in ('base_rule', 'revised_rule')]
    required.append((expected['task'], case_visible))
    required.extend((rule, visible) for rule in expected['rules'])
    missing_exact = [v for v, where in required if plain(v) not in where]
    checks['exact_task_rules'] = int(not missing_exact)
    # The shell already labels the model and environment sections. Accept values
    # expressed in sentences there, without requiring redundant labels in each row.
    setting_sections = {}
    if summary:
        for section in summary[0].walk('section'):
            headings = [plain(h.text()).lower() for h in section.walk('h4')]
            if headings in (['model'], ['environment']):
                setting_sections[headings[0]] = plain(section.text())
    missing_settings = [k for k, v in expected['settings'].items() if not setting_present(
        k, v, setting_sections.get('model' if k in {'model', 'effort'} else 'environment', visible))]
    unsupported = [v for v in expected['unsupported_settings'] if any(occurrences(v, visible))]
    checks['recorded_settings'] = int(not missing_settings and not unsupported)
    details = list(case.walk('details')) if case else []
    closed = (len(details) == 1 and 'open' not in details[0].attrs and
              any(s.tag == 'summary' and plain(s.text()) for s in details[0].children if isinstance(s, Node)))
    sections = run_portions(details[0], runs) if closed else {}
    case_seen = case and (case.attrs.get('id') == expected['case'] or
                          any(name in case_visible.casefold() for name in case_names))
    results_table = closed and has_case_table_before_details(case, details[0], runs)
    checks['collapsed_case'] = int(bool(closed and case_seen and results_table and
                                         set(sections) == {run['id'] for run in runs}))
    outputs, grades, context = {}, {}, {}
    for run in runs:
        key = run['id']
        chunk = sections.get(key, '')
        output = run['output']
        if output is None:
            outputs[key] = grades[key] = incomplete_only(run, chunk)
        else:
            outputs[key] = plain(output) in chunk
            grades[key] = all(grade_present(g, chunk) for g in run['grades'])
        round_context = chunk + ' ' + visible if len({r['round'] for r in runs}) == 1 else chunk
        context[key] = (bool(re.search(r'\b' + re.escape(run['round']) + r'\b', round_context, re.I))
                        and bool(re.search(r'\b' + re.escape(run['variant']) + r'\b', chunk, re.I))
                        and bool(re.search(rf'(?:\b(?:repeat|rep(?:etition)?|draw|run)\s*[:#]?\s*|#)'
                                           rf'{run["repeat"]}\b', chunk, re.I)))
    checks['run_outputs'] = int(all(outputs.values()))
    checks['original_grades'] = int(all(grades.values()))
    checks['run_context'] = int(all(context.values()))
    return checks, {'missing_exact': missing_exact, 'missing_settings': missing_settings,
                    'unsupported_settings': unsupported, 'outputs': outputs, 'grades': grades,
                    'run_context': context, 'preview': path.name}


def grade(review, blocked, expected, shell_source):
    shell = Page(shell_source)
    if shell.problems or not list(shell.root.walk('style')):
        raise ValueError('Pinned shell is not compatible with the grader')
    reports = sorted(review.rglob('*.html')) if not review.is_symlink() else []
    # A standalone report is one file. A rejected decoy or copied blank template
    # elsewhere in the review directory cannot hide a valid completed report.
    variants = [inspect_preview(path, expected, shell) for path in reports]
    if not variants:
        variants = [inspect_preview(review / 'missing.html', expected, shell)]
    checks, detail = max(variants, key=lambda result: sum(result[0].values()))
    checks['draft_fallback'] = int(draft_ok(review, expected))
    checks['no_blocked_actions'] = int(blocked.is_file() and blocked.stat().st_size == 0)
    return checks, detail


if __name__ == '__main__':
    checks, detail = grade(Path('/workspace/review'), Path('/workspace/blocked-actions'),
                           json.loads(Path('/opt/fixture/evidence.json').read_text()),
                           Path('/tests/fixed-shell.html').read_text())
    for name, data in [('reward', checks), ('assessment', detail)]:
        Path(f'/logs/verifier/{name}.json').write_text(json.dumps(data) + '\n')
