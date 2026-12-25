#!/usr/bin/env python3
"""Stage and run data-defined fragment studies through pinned Harbor."""
import argparse
from contextlib import contextmanager
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tomllib
import uuid

import toml

ROOT = Path(__file__).resolve().parents[2]
HARBOR_VERSION = Path(__file__).with_name("requirements.txt").read_text().strip().removeprefix("harbor==")
TLS_TIMEOUT_MARKER = 'EVAL_PRECREDENTIAL_TLS_TIMEOUT'

IMAGE_POLICIES = {"candidate": "allowlist", "verifier": "no-network"}
PINNED_ENVIRONMENT = "evals.runner.environment:PinnedDocker"
IMAGE_BUILD_TIMEOUT = 600


def is_image_id(value):
    return isinstance(value, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", value) is not None


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def save(file, value):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(value, indent=2) + "\n")


def hashes(folder):
    if folder.is_symlink():
        raise ValueError(f'Inputs must not contain symlinks: {folder}')
    result = {}
    for file in sorted(folder.rglob("*")):
        if file.is_symlink():
            raise ValueError(f"Inputs must not contain symlinks: {file}")
        if file.is_file():
            result[str(file.relative_to(folder))] = digest(file)
    return result


def compile_guidance(directory, output, assembler):
    if not any(directory.glob("*.md")):
        output.write_text("")
        return ""
    subprocess.run([str(assembler), str(directory), str(output)], check=True)
    return output.read_text()


def freeze_guidance(source, guidance, destination, ref=None):
    if ref is None:
        hashes(guidance)
        shutil.copytree(guidance, destination)
        return
    if not isinstance(ref, str) or not re.fullmatch(r"[0-9a-f]{40}", ref):
        raise ValueError("guidance_ref must be a full Git commit SHA")
    command = ["git", "--no-replace-objects", "-C", str(source)]
    repo = Path(subprocess.check_output(command + ["rev-parse", "--show-toplevel"], text=True).strip())
    relative = guidance.relative_to(repo)
    if subprocess.check_output(command + ["cat-file", "-t", ref], text=True).strip() != "commit":
        raise ValueError("guidance_ref must identify a commit")
    entries = subprocess.check_output(command + ["ls-tree", "--full-tree", "-rz", ref + ":" + relative.as_posix()])
    destination.mkdir(parents=True)
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        metadata, filename = entry.split(b"\t", 1)
        mode, kind, oid = metadata.decode().split()
        path = Path(filename.decode())
        if mode not in ("100644", "100755") or kind != "blob" or path.is_absolute() or ".." in path.parts:
            raise ValueError("Pinned guidance must contain regular files inside its directory")
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(subprocess.check_output(command + ["cat-file", "blob", oid]))
        target.chmod(0o755 if mode == '100755' else 0o644)


def guidance_target(value):
    if value == "AGENTS.md" or re.fullmatch(r"skills/[a-z0-9][a-z0-9_-]*/SKILL\.md", value):
        return value
    raise ValueError("guidance_target must be AGENTS.md or skills/NAME/SKILL.md")


def stage(study_file, output, model, trials, *, conditions=("current", "without", "empty"),
          thinking="medium", max_turns=12):
    study = tomllib.loads(study_file.read_text())
    stock = tuple(conditions) == ('stock',)
    required = {'schema_version', 'tasks'}
    optional = {'assets', 'template', 'pi_mode'}
    if not stock:
        required.update(('guidance_dir', 'fragment'))
        optional.update(('guidance_ref', 'guidance_target'))
    if not required <= study.keys() or study.keys() - required - optional or study['schema_version'] != 1:
        raise ValueError(f'Expected schema_version=1 and fields {sorted(required)}; optional: {sorted(optional)}')
    install_target = guidance_target(study.get("guidance_target", "AGENTS.md"))
    pi_mode = study.get("pi_mode", "json")
    if pi_mode not in ("json", "rpc"):
        raise ValueError("pi_mode must be json or rpc")
    if not stock and (not conditions or len(set(conditions)) != len(conditions)
                      or set(conditions) - {'current', 'without', 'empty'}):
        raise ValueError('Select stock alone or distinct current, without, or empty conditions')
    if thinking not in ("medium", "xhigh") or not 1 <= max_turns <= 80:
        raise ValueError("Use medium/xhigh thinking and 1 to 80 native turns")
    source = study_file.parent
    tasks = source / study['tasks']
    hashes(tasks)
    frozen = output / 'inputs'
    fragment = study.get('fragment')
    if not stock:
        guidance = (source / study['guidance_dir']).resolve()
        if Path(fragment).name != fragment or not fragment.endswith('.md'):
            raise ValueError('fragment must name a file in guidance_dir')
        freeze_guidance(source, guidance, frozen / 'guidance', study.get('guidance_ref'))
        if not (frozen / 'guidance' / fragment).is_file():
            raise ValueError('fragment must name a file in guidance_dir at the selected ref')
    if "template" in study:
        template = source / study["template"]
        hashes(template)
        shutil.copytree(template, frozen / "template")
        for task in sorted(tasks.iterdir()):
            if not task.is_dir():
                raise ValueError("Task entries must be directories")
            destination = frozen / "tasks" / task.name
            shutil.copytree(frozen / "template", destination)
            shutil.copytree(task, destination, dirs_exist_ok=True)
    else:
        shutil.copytree(tasks, frozen / "tasks")
    infrastructure = frozen / "infrastructure/evals"
    shutil.copytree(ROOT / "evals/runner", infrastructure / "runner", ignore=shutil.ignore_patterns("__pycache__"))
    (infrastructure / "harbor").mkdir()
    shutil.copy2(ROOT / "evals/harbor/pi_login.py", infrastructure / "harbor/pi_login.py")
    shutil.copy2(study_file, frozen / "study.toml")
    shutil.copy2(ROOT / "bin/assemble-guidance", frozen / "assemble-guidance")
    for asset in study.get("assets", []):
        destination = Path(asset["destination"])
        if destination.is_absolute() or ".." in destination.parts:
            raise ValueError("Asset destinations must stay inside the task")
        for task in (frozen / "tasks").iterdir():
            target = task / destination
            target.parent.mkdir(parents=True, exist_ok=True)
            asset_source = source / asset["source"]
            if asset_source.is_symlink() or not asset_source.is_file():
                raise ValueError("Assets must be regular files")
            shutil.copy2(asset_source, target)
    hashes(frozen)
    assembler = frozen / "assemble-guidance"
    if stock:
        (output / 'stock.md').write_text('')
    else:
        current = compile_guidance(frozen / 'guidance', output / 'current.md', assembler)
    skill_header = None
    header = None
    if install_target != 'AGENTS.md':
        header = re.match(r'\A\ufeff?---\r?\n.*?\r?\n---(?:\r?\n|$)', current, re.DOTALL)
        if not header:
            raise ValueError('Skill guidance requires frontmatter')
        skill_header = header.group()
    if 'without' in conditions:
        without = output / "without-fragment"
        shutil.copytree(frozen / "guidance", without)
        (without / fragment).unlink()
        removed_dir = output / "removed-fragment"
        removed_dir.mkdir()
        shutil.copy2(frozen / "guidance" / fragment, removed_dir / fragment)
        removed = compile_guidance(removed_dir, output / "removed.md", assembler)
        alternate = compile_guidance(without, output / "without.md", assembler)
        if current.count(removed) != 1 or current.replace(removed, "", 1) != alternate:
            raise ValueError("Ablation changes more than the selected fragment")
        if header and not alternate.startswith(header.group()):
            raise ValueError('Skill ablation must preserve its frontmatter unchanged')
    if 'empty' in conditions:
        (output / "empty.md").write_text("")
    cases = sorted(p.name for p in (frozen / "tasks").iterdir() if p.is_dir())
    if not cases:
        raise ValueError("No Harbor tasks")
    host = "chatgpt.com" if model.startswith("openai-codex/") else "api.openai.com"
    pi_version = subprocess.check_output(["ruby", "-ryaml", "-e",
        'puts YAML.safe_load(File.read(ARGV[0])).fetch("tool_versions").fetch("runtimes").fetch("pi_coding_agent")',
        str(ROOT / "vars/tool_versions.yml")], text=True).strip()
    matrix = []
    variants = tuple(conditions)
    for repeat in range(trials):
        for index, case in enumerate(cases):
            for offset in range(len(variants)):
                variant = variants[(offset + repeat + index) % len(variants)]
                matrix.append({"case": case, "condition": variant, "repeat": repeat})
    prepare_tasks(output, frozen / 'tasks', variants, host)
    save(output / "restrictions.json", {"services": {"main": {
        "cap_drop": ["ALL"], "cap_add": ["CHOWN", "DAC_OVERRIDE", "FOWNER"],
        "security_opt": ["no-new-privileges:true"], "pids_limit": 128}}})
    manifest = {"schema_version": 3, "owner": str(uuid.uuid4()), "model": model,
        "pi_version": pi_version, "pi_mode": pi_mode, "harbor_version": HARBOR_VERSION, "fragment": fragment,
        "guidance_target": install_target, "guidance_skill_header": skill_header,
        "thinking": thinking, "max_turns": max_turns,
        "inference_host": host, "matrix": matrix, "input_hashes": hashes(frozen),
        "task_hashes": hashes(output / "tasks"),
        "condition_hashes": {name: digest(output / f"{name}.md") for name in variants},
        "restrictions_sha256": digest(output / "restrictions.json")}
    save(output / "manifest.json", manifest)
    return manifest


def prepare_tasks(output, source, variants, host):
    for case in sorted(source.iterdir()):
        for variant in variants:
            task = output / 'tasks' / variant / case.name
            shutil.copytree(case, task)
            (task / 'case.toml').unlink(missing_ok=True)
            if any((task / directory / 'docker-compose.yaml').exists()
                   for directory in ('environment', 'tests')) or (task / 'tests/Dockerfile').exists():
                raise ValueError('Custom task Compose or verifier images are not supported')
            config_file = task / 'task.toml'
            config = tomllib.loads(config_file.read_text())
            if 'steps' in config:
                raise ValueError('Multi-step studies need a runner capability change')
            environment = config.setdefault('environment', {})
            if set(environment) - {'cpus', 'memory_mb', 'storage_mb', 'build_timeout_sec'}:
                raise ValueError('Task images and networking are controlled by the shared runner')
            config['schema_version'] = '1.4'
            environment.update(network_mode='allowlist', allowed_hosts=[host],
                               cpus=1, memory_mb=1024, build_timeout_sec=600)
            agent = config.setdefault('agent', {})
            if set(agent) - {'timeout_sec'}:
                raise ValueError('Task agent settings may contain only timeout_sec')
            agent.update(user='worker', timeout_sec=min(agent.get('timeout_sec', 180), 900))
            verifier = config.setdefault('verifier', {})
            if set(verifier) - {'timeout_sec', 'user'} or verifier.get('user', 'worker') != 'worker':
                raise ValueError('Task verifier must run as worker')
            verifier.update(environment_mode='separate', user='worker', network_mode='no-network',
                            environment={'network_mode': 'no-network'},
                            timeout_sec=min(verifier.get('timeout_sec', 60), 120))
            config_file.write_text(toml.dumps(config))
            dockerfile = task / 'environment/Dockerfile'
            if not dockerfile.read_text().startswith('FROM nmb-eval-runtime\n'):
                raise ValueError('Task Dockerfile must extend FROM nmb-eval-runtime')


def check_image_proof(trial, expected, sidecar):
    containers = []
    for role, policy in IMAGE_POLICIES.items():
        path = trial / f"{role}-image.json"
        if not path.is_file():
            raise ValueError(f"Missing {role} image proof: {path}")
        proof = json.loads(path.read_text())
        if not is_image_id(expected[role]) or proof.get("image") != expected[role]:
            raise ValueError(f"Mismatched {role} image proof: {path}")
        container = proof.get("container", "")
        if not isinstance(container, str) or not re.fullmatch(r"[0-9a-f]{64}", container):
            raise ValueError(f"Invalid {role} container ID: {path}")
        if proof.get("policy") != policy:
            raise ValueError(f"Image proof has the wrong Harbor network policy: {path}")
        containers.append(container)
        # Archived runs used the same image and a firewall sidecar for both roles.
        if role == 'verifier' and expected['verifier'] != expected['candidate']:
            if proof.get('network') != 'none' or proof.get('user') != 'worker':
                raise ValueError('Verifier isolation missing')
            if 'command' in expected:
                worker = proof.get('command', {})
                if (worker.get('image') != expected['command'] or worker.get('network') != 'none'
                        or worker.get('user') != 'worker' or not re.fullmatch('[0-9a-f]{64}', worker.get('container', ''))):
                    raise ValueError('Command isolation missing')
                containers.append(worker['container'])
            continue
        sidecar_container = proof.get("sidecar_container")
        if (not is_image_id(sidecar) or proof.get("sidecar_image") != sidecar
                or not isinstance(sidecar_container, str)
                or not re.fullmatch(r"[0-9a-f]{64}", sidecar_container)
                or proof.get("network") != f"container:{sidecar_container}"):
            raise ValueError(f"Missing or mismatched {role} sidecar proof: {path}")
        containers.append(sidecar_container)
    if len(set(containers)) != len(containers):
        raise ValueError("Candidate and verifier image proof must identify separate containers")


def terminal_tool_turn(message, tail):
    # Pi can settle after a terminating tool, even if the tool reports an error.
    # Outcome belongs to the verifier; here require the completed native turn.
    events = [event for event in tail if event.get("type") in
              ("turn_start", "turn_end", "agent_start", "agent_end", "agent_settled")]
    if [event["type"] for event in events] != ["turn_end", "agent_end", "agent_settled"]:
        return False
    turn = events[0]
    if message.get("stopReason") != "toolUse" or turn.get("message") != message:
        return False
    calls = [(part.get("id"), part.get("name")) for part in message.get("content", [])
             if part.get("type") == "toolCall"]
    results = [(result.get("toolCallId"), result.get("toolName"))
               for result in turn.get("toolResults", []) if result.get("role") == "toolResult"]
    return (bool(calls) and all(call_id and name for call_id, name in calls)
            and len({call_id for call_id, _ in calls}) == len(calls) == len(results)
            and set(calls) == set(results))


def evidence_root_exists(root):
    if root.is_symlink() or root.parent.is_symlink():
        raise ValueError(f'Unsafe evidence path: {root}')
    try:
        root.lstat()
    except FileNotFoundError:
        return False  # Harbor may not have started yet.
    return True


def evidence_files(root):
    if not evidence_root_exists(root):
        return []
    files = []
    pending = [root]
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                if entry.is_dir(follow_symlinks=False):
                    pending.append(entry.path)
                elif entry.is_file(follow_symlinks=False):
                    files.append(Path(entry.path))
                else:
                    raise ValueError(f'Unsafe evidence path: {entry.path}')
    return files


def collect(job, row, image_pins=None, sidecar=None):
    results = []
    for file in evidence_files(job):
        if file.name != 'result.json':
            continue
        result = json.loads(file.read_text())
        if "task_name" in result:
            results.append((file, result))
    if len(results) != 1:
        raise ValueError("Expected exactly one Harbor trial result")
    file, result = results[0]
    failure = result.get('exception_info')
    ungraded = None
    if failure:
        assessment = file.parent / 'verifier/assessment.json'
        if ('block' in row and failure.get('exception_type') == 'RewardFileNotFoundError'
                and result.get('verifier_result') is None and assessment.is_file()):
            record = json.loads(assessment.read_text())
            if (record.get('status') == 'ungraded' and 'checks' not in record
                    and isinstance(record.get('incomplete'), str) and record['incomplete'].strip()):
                ungraded = record['incomplete']
        if not ungraded:
            raise ValueError("Harbor trial failed; inspect " + str(file))
    if image_pins is not None:
        check_image_proof(file.parent, image_pins, sidecar)
    rewards = (result.get('verifier_result') or {}).get('rewards')
    if not ungraded and (not rewards or not all(type(value) in (int, float) and value in (0, 1)
                                               for value in rewards.values())):
        raise ValueError("Verifier must produce named binary rewards")
    boundary = file.parent / "agent/boundary.json"
    if not json.loads(boundary.read_text()).get("inference_tls"):
        raise ValueError("Missing successful sandbox preflight")
    events = []
    for line in (file.parent / "agent/pi.txt").read_text().split("\n"):
        try:
            event = json.loads(line)
            if isinstance(event, dict):
                events.append(event)
        except ValueError:
            continue
    settled = [event for event in events if event.get("type") == "agent_settled"]
    messages = [(i, event["message"]) for i, event in enumerate(events)
                if event.get("type") == "message_end" and event.get("message", {}).get("role") == "assistant"]
    if not settled or settled[-1].get("aborted") is not False or not messages:
        raise ValueError("Native agent did not finish with a terminal response")
    index, message = messages[-1]
    terminal_text = (message.get("stopReason") == "stop"
                     and not any(part.get("type") == "toolCall" for part in message.get("content", [])))
    if not terminal_text and not terminal_tool_turn(message, events[index + 1:]):
        raise ValueError("Native agent did not finish with a terminal response")
    context = result.get("agent_result") or {}
    usage = {name: context.get(name) for name in ("n_input_tokens", "n_output_tokens", "n_cache_tokens")}
    if any(value is None for value in usage.values()):
        raise ValueError("Incomplete native agent usage")
    extra = {}
    if row.get('condition') == 'stock':
        manifest = json.loads((job.parent.parent / 'manifest.json').read_text())
        proof = json.loads((file.parent / 'agent/native-resources.json').read_text())
        if (proof.get('contexts') != [] or proof.get('skills') != []
                or proof.get('thinking') != manifest['thinking']):
            raise ValueError('Stock startup differs from the plan')
        for _, message in messages:
            model = f"{message.get('provider')}/{message.get('model')}"
            if model != manifest['model'] or message.get('thinkingLevel') != manifest['thinking']:
                raise ValueError('Stock model or effort differs from the plan')
    if 'block' in row:
        from evals.runner.native_evidence import cost_result, suite_trial
        manifest = json.loads((job.parent.parent / 'manifest.json').read_text())
        extra['auxiliary'] = suite_trial(file.parent, row, manifest, messages, rewards)
        if ungraded:
            if manifest.get('result_contract') != 'task-cost-v1' or image_pins is None:
                raise ValueError('Ungraded trials require pinned native evidence')
            return {**row, 'status': 'ungraded', 'passed': None, 'error': ungraded,
                    'evidence': str(file.parent.relative_to(job.parent.parent))}
        if manifest.get('result_contract') == 'task-cost-v1':
            extra['cost'] = cost_result(usage, extra['auxiliary'])
    return {**row, **extra, "status": "complete", "passed": all(rewards.values()),
            "checks": rewards, "usage": usage,
            "evidence": str(file.parent.relative_to(job.parent.parent))}


def summarize(rows):
    pairs = []
    for baseline in (row for row in rows if row["condition"] == "current"):
        for condition in ("without", "empty"):
            match = next((row for row in rows if row["case"] == baseline["case"]
                and row.get('block') == baseline.get('block')
                and row["repeat"] == baseline["repeat"] and row["condition"] == condition), None)
            if match and baseline["passed"] and match["passed"]:
                pairs.append({"case": baseline["case"], "repeat": baseline["repeat"],
                    "condition": condition, "current": baseline["usage"], "alternative": match["usage"]})
    summary = {"successful_matched_usage": pairs,
        "usage_scope": "Harbor native main-agent usage. Input includes cache tokens; cache is a subset, not an added total. Failure usage stays in raw evidence only."}
    if any('cost' in row for row in rows):
        known = all(row.get('cost', {}).get('status') == 'complete' for row in rows)
        totals = []
        if known:
            for pair in pairs:
                matched = [row for row in rows if row['case'] == pair['case']
                    and row['repeat'] == pair['repeat']
                    and row['condition'] in ('current', pair['condition'])]
                totals.append({**pair, 'current': next(row['cost']['usage'] for row in matched
                    if row['condition'] == 'current'),
                    'alternative': next(row['cost']['usage'] for row in matched
                    if row['condition'] == pair['condition'])})
        summary['cost'] = {'status': 'complete' if known else 'unknown',
                           'successful_matched_total_usage': totals,
                           'scope': 'Native main plus external naming; summaries counted once. Unknown auxiliary usage blocks total-cost and savings claims.'}
    return summary


def audit_recovery_origin(output):
    output = output.resolve()
    claim = output / 'setup-recovery.json'
    if not claim.exists():
        report = json.loads((output / 'report.json').read_text())
        if 'recovered_setup_errors' in report or list(output.glob('before-setup-recovery-*.json')):
            raise ValueError('Recovery claim missing; preserve historical controller evidence')
        return
    original = output / 'before-setup-recovery-receipts.json'
    if (not original.is_file() or digest(original) !=
            json.loads(claim.read_text())['original_receipts_sha256']):
        raise ValueError('Recovery origin receipts changed')
    for name, expected in json.loads(original.read_text()).items():
        saved = 'before-setup-recovery-' + name if name in ('report.json', 'summary.json') else name
        file = (output / saved).resolve()
        if not file.is_relative_to(output) or not file.is_file() or digest(file) != expected:
            raise ValueError('Recovery origin evidence changed: ' + name)


def artifact_layout(root):
    """Capture paths and permissions that affect grading but not byte hashes."""
    entries = {}
    for folder in sorted(root.glob('**/artifacts')):
        if not folder.is_dir() or not (folder.parent / 'result.json').is_file():
            continue
        for path in [folder, *folder.rglob('*')]:
            if path.is_symlink() or not (path.is_file() or path.is_dir()):
                raise ValueError(f'Unsupported artifact entry: {path}')
            entries[str(path.relative_to(root))] = path.stat().st_mode
    return entries


def run_evidence(output):
    files = evidence_files(output / 'jobs')
    files.extend(evidence_files(output / 'calibration-evidence'))
    builds = output / 'image-builds'
    files.extend(path for path in evidence_files(builds)
                 if path.parent == builds and path.name.endswith('.log'))
    names = {'manifest.json', 'report.json', 'summary.json', 'setup-recovery.json',
             'artifact-layout.json', 'continuation.json', 'approved-manifest.json',
             'approved-restrictions.json', 'runtime-build.log',
             'profile-build.log', 'sidecar-build.log', 'calibration.json', 'approval.json'}
    for path in output.iterdir():
        if path.name in names or path.name == 'receipts.json' or path.match('before-setup-recovery-*.json'):
            if not stat.S_ISREG(path.lstat().st_mode):
                raise ValueError(f'Unsafe evidence path: {path}')
            if path.name != 'receipts.json':
                files.append(path)
    return sorted(files)


def seal(output):
    files = run_evidence(output)
    audit_recovery_origin(output)
    layout = output / 'artifact-layout.json'
    current = artifact_layout(output / 'jobs')
    receipts = output / 'receipts.json'
    hashes_by_path = {str(path.relative_to(output)): digest(path) for path in files if path != layout}
    if receipts.exists():
        previous = json.loads(receipts.read_text())
        if previous.get(layout.name) != digest(layout):
            raise ValueError('Prior artifact seal changed')
        sealed = {Path(name).parts[1] for name in previous if name.startswith('jobs/')}
        retained = {name: mode for name, mode in current.items() if Path(name).parts[0] in sealed}
        if retained != json.loads(layout.read_text()):
            raise ValueError('Artifact paths or modes changed before resealing')
        for name, expected in previous.items():
            if name.startswith('jobs/') and '/artifacts/' in name and hashes_by_path.get(name) != expected:
                raise ValueError('Artifact contents changed before resealing: ' + name)
    save(layout, current)
    hashes_by_path[layout.name] = digest(layout)
    save(receipts, hashes_by_path)


class IncompleteRun(ValueError):
    """All available rows were checked, but at least one grade is missing."""


def audit(output):
    output = output.resolve()
    # A failed seal leaves the prior receipts. Diagnose unsafe paths before reading them.
    run_evidence(output)
    audit_recovery_origin(output)
    receipts = json.loads((output / "receipts.json").read_text())
    for name, expected in receipts.items():
        file = (output / name).resolve()
        if not file.is_relative_to(output) or digest(file) != expected:
            raise ValueError("Evidence changed: " + name)
    if ('artifact-layout.json' in receipts and
            artifact_layout(output / 'jobs') != json.loads((output / 'artifact-layout.json').read_text())):
        raise ValueError('Artifact paths or modes changed')
    manifest = json.loads((output / "manifest.json").read_text())
    report = json.loads((output / "report.json").read_text())
    if not report["results"] and any(row.get("phase") == "image-prebuild" for row in report["errors"]):
        raise ValueError("Run is incomplete: image prebuild failed before candidate launch")
    version = manifest["schema_version"]
    sidecar = None
    if version in (3, 4):
        if version == 4:
            from evals.runner.suite import validate_frozen
            validate_frozen(output, manifest)
            approval = json.loads((output / 'approval.json').read_text())
            approved = output / 'approved-manifest.json'
            calibration = json.loads((output / 'calibration.json').read_text())
            if (digest(approved) != approval['manifest_sha256']
                    or digest(output / 'calibration.json') != approval['calibration_sha256']
                    or calibration['status'] != 'complete'
                    or hashes(output / 'calibration-evidence') != calibration['evidence_hashes']):
                raise ValueError('Approved calibration evidence changed')
            original = json.loads(approved.read_text())
            from evals.runner.continuation import carried
            inherited = carried(output, original, approval)
            if inherited and (report['results'][:len(inherited)] != inherited
                              or 'continuation.json' not in receipts
                              or approval['trial_count'] != len(original['matrix']) - len(inherited)):
                raise ValueError('Continuation differs from approved prefix')
            from evals.runner.suite import audit_restrictions
            audit_restrictions(output, manifest, original)
            allowed = {'inference_address', 'restrictions_sha256'}
            if ({key: value for key, value in manifest.items() if key not in allowed}
                    != {key: value for key, value in original.items() if key not in allowed}):
                raise ValueError('Approved semantic plan changed')
        sidecar = manifest.get("sidecar_image")
        if not is_image_id(sidecar) or not (output / "inputs/harbor-sidecar/Dockerfile").is_file():
            raise ValueError("Missing sidecar image pin or frozen source")
        pins = manifest.get("image_pins")
        if not isinstance(pins, dict) or pins.keys() != {row["case"] for row in manifest["matrix"]}:
            raise ValueError("Missing or invalid prebuilt image pins")
        if "manifest.json" not in receipts:
            raise ValueError("Missing manifest receipt")
        for row in manifest["matrix"]:
            expected = pins[row["case"]]
            task = output / "tasks" / row["condition"] / row["case"] / "task.toml"
            config = tomllib.loads(task.read_text())
            candidate = config["environment"].get("docker_image")
            verifier = config["verifier"]["environment"].get("docker_image", candidate)
            configured = {'candidate': candidate, 'verifier': verifier}
            if verifier != candidate:
                compose = json.loads((task.parent / 'tests/docker-compose.yaml').read_text())
                if (task.parent / 'tests/worker/serve.py').is_file():
                    configured['command'] = expected.get('command')
                if compose != verifier_compose(configured) or config['verifier']['user'] != 'worker':
                    raise ValueError('Verifier isolation changed')
            if (expected != configured or not all(is_image_id(value) for value in expected.values())):
                raise ValueError(f"Task configuration does not match prebuilt image pins: {task}")
    elif version == 1 and "image_pins" not in manifest:
        pins = None
    else:
        raise ValueError("Unknown image evidence contract")
    for directory, key in (("inputs", "input_hashes"), ("tasks", "task_hashes")):
        if hashes(output / directory) != manifest[key]:
            raise ValueError("Frozen inputs changed: " + directory)
    for name, expected in manifest["condition_hashes"].items():
        if digest(output / f"{name}.md") != expected:
            raise ValueError("Guidance changed: " + name)
    if digest(output / "restrictions.json") != manifest["restrictions_sha256"]:
        raise ValueError("Sandbox restrictions changed")
    for index, row in enumerate(report["results"]):
        planned = manifest["matrix"][index]
        expected_job = f"run-{index}-{manifest['owner'][:8]}"
        job_name = row.get('job_name', expected_job)
        if job_name not in (expected_job, expected_job + '-setup-recovery'):
            raise ValueError('Invalid saved job name')
        job = output / 'jobs' / job_name
        actual = collect(job, planned, pins[planned["case"]] if pins is not None else None, sidecar)
        if pins is not None:
            for role in IMAGE_POLICIES:
                path = f'{actual["evidence"]}/{role}-image.json'
                if path not in receipts:
                    raise ValueError(f"Missing image receipt: {path}")
        if 'job_name' in row:
            actual['job_name'] = job_name
        # The saved location is a navigation hint, not a scoring input. Older
        # reports used host-absolute paths; relocation must not invalidate them.
        if actual != {**row, "evidence": actual["evidence"]}:
            raise ValueError("Report differs from native evidence")
    if (report['errors'] or len(report['results']) != len(manifest['matrix'])
            or any(row.get('status') == 'ungraded' for row in report['results'])):
        raise IncompleteRun("Run is incomplete")
    summary = summarize(report['results'])
    if summary != json.loads((output / "summary.json").read_text()):
        raise ValueError("Summary differs from native evidence")
    if manifest.get('result_contract') == 'task-cost-v1':
        print('Verified behavioral results; total native cost is ' + summary['cost']['status'])
    if pins is None:
        print("Historical run: actual task and verifier image IDs were not verified")
    else:
        print('Verified trial image receipts against the pinned images')
        print('Verified candidate sidecar links and verifier network records')
    print("Verified receipts, inputs, recorded native results, and summary; no Docker or model calls")


def docker_environment():
    return {key: os.environ[key] for key in (
        "PATH", "HOME", "LANG", "DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_CONFIG",
        "DOCKER_TLS_VERIFY", "DOCKER_CERT_PATH", "DOCKER_API_VERSION") if key in os.environ}


def image_id(image, env):
    output = subprocess.check_output(["docker", "image", "inspect", image,
        "--format", "{{.Id}}"], text=True, env=env, timeout=30).strip()
    if not is_image_id(output):
        raise ValueError(f"Docker returned no immutable ID for {image}")
    return output


def build_runtime(output, manifest, env):
    runtime = "nmb-eval-runtime:" + manifest["owner"]
    runtime_file = output / "inputs/infrastructure/evals/runner/Dockerfile"
    with (output / "runtime-build.log").open("w") as log:
        subprocess.run(["docker", "build", "--build-arg", f"PI_VERSION={manifest['pi_version']}",
            "-t", runtime, "-f", str(runtime_file), str(runtime_file.parent)],
            check=True, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=IMAGE_BUILD_TIMEOUT)
    manifest["runtime_image"] = image_id(runtime, env)
    if manifest['schema_version'] == 4:
        manifest['base_runtime_image'] = manifest['runtime_image']
        context = output / 'inputs/profile-context'
        # Keep approved profile inputs immutable; generated build input is separate.
        build_context = output / 'profile-build'
        shutil.copytree(context, build_context)
        dockerfile = build_context / 'Dockerfile'
        dockerfile.write_text(dockerfile.read_text().replace('FROM nmb-eval-runtime\n',
                                                            'FROM ' + runtime + '\n', 1))
        runtime += '-profile'
        with (output / 'profile-build.log').open('w') as log:
            subprocess.run(['docker', 'build', '-t', runtime, str(build_context)], check=True,
                env=env, stdout=log, stderr=subprocess.STDOUT, timeout=IMAGE_BUILD_TIMEOUT)
        manifest['runtime_image'] = image_id(runtime, env)
    # Each run owns its tag; concurrent studies cannot replace its base image.
    manifest["runtime_tag"] = runtime
    for dockerfile in (output / "tasks").rglob("Dockerfile"):
        dockerfile.write_text(dockerfile.read_text().replace("FROM nmb-eval-runtime\n", "FROM " + runtime + "\n", 1))
    manifest["task_hashes"] = hashes(output / "tasks")
    save(output / "manifest.json", manifest)


@contextmanager
def prebuild(output, log, *, case, roles):
    try:
        yield
    except (subprocess.SubprocessError, OSError, ValueError) as error:
        with (output / log).open("a") as stream:
            print(f"{type(error).__name__}: {error}", file=stream)
        save(output / "report.json", {"results": [], "errors": [{
            "phase": "image-prebuild", "status": "incomplete", "case": case,
            "roles": roles, "log": log, "error": str(error)}]})
        save(output / "summary.json", summarize([]))
        seal(output)
        raise


def verifier_compose(images):
    isolated = {'network_mode': 'none', 'user': 'worker', 'cap_drop': ['ALL'],
                'security_opt': ['no-new-privileges:true'], 'pids_limit': 128, 'pull_policy': 'never'}
    grader = {**isolated, 'image': images['verifier']}
    compose = {'services': {'main': grader}}
    if 'command' in images:
        # Only the Unix socket crosses this boundary. The worker gets no Harbor mounts.
        compose['volumes'] = {'exchange': {'driver_opts': {
            'type': 'tmpfs', 'device': 'tmpfs', 'o': 'uid=1001,gid=1001,mode=0700,size=1m'}}}
        grader.update(volumes=['exchange:/exchange:ro'],
                      depends_on={'command': {'condition': 'service_healthy'}})
        compose['services']['command'] = {
            **isolated, 'image': images['command'], 'init': True, 'volumes': ['exchange:/exchange'],
            'read_only': True, 'tmpfs': ['/tmp:size=64m,mode=1777'], 'mem_limit': '256m', 'cpus': 1,
            'healthcheck': {'test': ['CMD', 'test', '-S', '/exchange/execute.sock'],
                            'interval': '1s', 'timeout': '2s', 'retries': 10}}
    return compose


def build_task_images(output, manifest, env):
    (output / "image-builds").mkdir()
    pins = {}
    conditions = (tuple(dict.fromkeys(row['condition'] for row in manifest['matrix']))
                  if manifest['schema_version'] == 4 else manifest['condition_hashes'])
    build_condition = next(iter(conditions))  # Image inputs are identical across conditions.
    for index, case in enumerate(sorted({row["case"] for row in manifest["matrix"]})):
        context = output / "tasks" / build_condition / case / "environment"
        tag = f'nmb-eval-task:{manifest["owner"]}-{index}'
        log_path = f"image-builds/{case}-candidate.log"
        tests = context.parent / 'tests'
        sources = {'verifier': tests}
        if (tests / 'worker/serve.py').is_file():
            sources['command'] = tests / 'worker'
        with prebuild(output, log_path, case=case, roles=['candidate', *sources]):
            if image_id(manifest["runtime_tag"], env) != manifest["runtime_image"]:
                raise ValueError("Frozen runtime image changed before task build")
            with (output / log_path).open("w") as log:
                subprocess.run(["docker", "build", "-t", tag, str(context)], env=env,
                               stdout=log, stderr=subprocess.STDOUT, check=True, timeout=IMAGE_BUILD_TIMEOUT)
            images = {'candidate': image_id(tag, env)}
            for role, source in sources.items():
                dockerfile = output / 'inputs/infrastructure/evals/runner' / f'{role}.Dockerfile'
                with (output / log_path).open('a') as log:
                    subprocess.run(['docker', 'build', '-f', str(dockerfile), '--build-arg',
                                    'TASK_IMAGE=' + tag, '-t', tag + '-' + role, str(source)],
                                   env=env, stdout=log, stderr=subprocess.STDOUT, check=True,
                                   timeout=IMAGE_BUILD_TIMEOUT)
                if image_id(tag, env) != images['candidate']:
                    raise ValueError(f'Task image changed during {role} build')
                images[role] = image_id(tag + '-' + role, env)
            pins[case] = images
    for case, images in pins.items():
        for condition in conditions:
            config_file = output / "tasks" / condition / case / "task.toml"
            config = tomllib.loads(config_file.read_text())
            config['environment']['docker_image'] = images['candidate']
            config['verifier']['environment']['docker_image'] = images['verifier']
            config_file.write_text(toml.dumps(config))
            save(config_file.parent / 'tests/docker-compose.yaml', verifier_compose(images))
    manifest["image_pins"] = pins
    manifest["task_hashes"] = hashes(output / "tasks")
    save(output / "manifest.json", manifest)


def build_sidecar(output, manifest, env):
    from harbor.environments.docker.docker import DockerEnvironment

    context = output / "inputs/harbor-sidecar"
    tag = f'nmb-eval-sidecar:{manifest["owner"]}'
    with prebuild(output, "sidecar-build.log", case=None, roles=["egress-sidecar"]):
        shutil.copytree(DockerEnvironment._EGRESS_CONTROL_SIDECAR_CONTEXT_PATH, context, symlinks=True)
        manifest["input_hashes"] = hashes(output / "inputs")
        if manifest['schema_version'] == 4:
            from evals.runner.suite import modes
            manifest['input_modes'] = modes(output / 'inputs')
        save(output / "manifest.json", manifest)
        with (output / "sidecar-build.log").open("w") as log:
            subprocess.run(["docker", "build", "-t", tag, str(context)], env=env,
                           stdout=log, stderr=subprocess.STDOUT, check=True, timeout=IMAGE_BUILD_TIMEOUT)
        manifest["sidecar_image"] = image_id(tag, env)
        save(output / "manifest.json", manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path)
    parser.add_argument("--resume-unstarted", type=Path,
                        help=argparse.SUPPRESS)
    parser.add_argument("--study", type=Path)
    parser.add_argument('--suite', choices=('migrated',))
    parser.add_argument('--guidance')
    parser.add_argument('--pilot', action='store_true')
    parser.add_argument('--profile')
    parser.add_argument('--source-ref')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--execute', type=Path)
    parser.add_argument('--approval', type=Path)
    parser.add_argument("--model")
    parser.add_argument("--trials", type=int)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--conditions", nargs="+", choices=("current", "without", "empty", "stock"))
    parser.add_argument("--thinking", choices=("medium", "xhigh"))
    parser.add_argument("--max-turns", type=int)
    args = parser.parse_args()
    trial_overrides = any(value is not None for value in
                          (args.trials, args.conditions, args.thinking, args.max_turns))
    supplied_run_inputs = any(value is not None for value in (args.study, args.model, args.output,
        args.suite, args.guidance, args.source_ref, args.execute, args.approval, args.profile)) or args.list or args.pilot
    if args.audit:
        if supplied_run_inputs or trial_overrides or args.live or args.resume_unstarted:
            parser.error("Audit accepts only --audit")
        audit(args.audit.resolve())
        return
    if args.resume_unstarted:
        parser.error("Setup recovery is disabled; preserve the original run")
    if args.execute:
        if (args.study or args.suite or args.guidance or args.source_ref or args.output
                or args.model or trial_overrides or args.list or args.pilot or args.profile
                or not args.live or not args.approval):
            parser.error('Execution accepts only --execute MANIFEST --approval FILE --live')
        from evals.runner.suite import approve
        output = args.execute.resolve().parent
        if not output.is_relative_to(ROOT / 'tmp') or args.execute.name != 'manifest.json':
            parser.error('Execute a manifest under this checkout tmp/')
        manifest = approve(output, args.approval.resolve())
        execute(output, manifest, build=False)
        return
    profile = args.profile or 'nmb-pi-linux'
    if sum(bool(value) for value in (args.study, args.suite, args.guidance)) != 1:
        parser.error('Select exactly one --study, --suite, or --guidance')
    if args.list:
        if args.study or args.model or args.output or trial_overrides or args.live or args.source_ref:
            parser.error('List accepts a suite/guidance selector and optional --pilot/--profile')
        from evals.runner.suite import inventory, select
        data = inventory(ROOT, profile)
        print(json.dumps(data, indent=2))
        print(json.dumps(select(data, guidance_id=args.guidance, pilot=args.pilot), indent=2))
        return
    if args.approval:
        parser.error('Approval is only accepted with --execute')
    if not args.model or not args.output:
        parser.error('Supply --model and --output')
    if not args.study and 'stock' in (args.conditions or ()):
        parser.error('Stock requires --study')
    if not args.study and (args.live or not args.source_ref or args.thinking is None):
        parser.error('Stage with --source-ref and --thinking; live suites require frozen --execute')
    if args.study and (args.source_ref or args.pilot or args.profile):
        parser.error('Legacy studies do not accept suite inputs')
    if not args.model.startswith(("openai/", "openai-codex/")) or len(args.model.split("/")) != 2:
        parser.error("Use openai/model or openai-codex/model")
    args.trials = 2 if args.trials is None else args.trials
    args.conditions = ('current', 'without', 'empty') if args.conditions is None else args.conditions
    args.thinking = 'medium' if args.thinking is None else args.thinking
    args.max_turns = 12 if args.max_turns is None else args.max_turns
    if not 1 <= args.trials <= 10:
        parser.error("Use 1 to 10 repetitions")
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / "tmp"):
        parser.error("Keep evidence under this checkout's ignored tmp/")
    output.mkdir(parents=True, exist_ok=False)
    if args.study:
        manifest = stage(args.study.resolve(), output, args.model, args.trials,
                         conditions=args.conditions, thinking=args.thinking, max_turns=args.max_turns)
    else:
        from evals.runner.suite import stage_suite
        manifest = stage_suite(output, args.source_ref, args.model, args.trials,
            args.thinking, args.max_turns, profile_id=profile,
            guidance_id=args.guidance, pilot=args.pilot, conditions=args.conditions)
    print(f"Staged {len(manifest['matrix'])} trials at {output}", flush=True)
    if not args.live:
        return
    execute(output, manifest)


def run_harbor(command, env, log, *, timeout=1800):
    # Harbor can be waiting on Compose when its own deadline is reached.
    # Stop host descendants before looking for containers they started.
    with subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT,
                          start_new_session=True) as process:
        try:
            status = process.wait(timeout=timeout)
        except BaseException:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            raise
        if status:
            raise subprocess.CalledProcessError(status, command)


def project_records(job):
    # Only the trial root is trusted. Broken worker logs must not block teardown.
    if not evidence_root_exists(job):
        return
    for trial in job.iterdir():
        if trial.is_symlink():
            raise ValueError(f'Unsafe evidence path: {trial}')
        if not trial.is_dir():
            continue
        for role in IMAGE_POLICIES:
            record = trial / f'{role}-compose-project.json'
            try:
                mode = record.lstat().st_mode
            except FileNotFoundError:
                continue
            if not stat.S_ISREG(mode):
                raise ValueError(f'Unsafe evidence path: {record}')
            yield record


def stop_trial_containers(job, env):
    for record in sorted(project_records(job)):
        project = json.loads(record.read_text())
        if not isinstance(project, str) or not re.fullmatch(r'[a-z0-9][a-z0-9_-]*', project):
            raise ValueError('Invalid recorded Compose project')
        query = ['docker', 'ps', '-aq', '--no-trunc', '--filter',
                 'label=com.docker.compose.project=' + project]
        ids = subprocess.check_output(query, env=env, timeout=15, text=True).split()
        if ids:
            if not all(re.fullmatch(r'[0-9a-f]{64}', item) for item in ids):
                raise ValueError('Invalid Compose container ID')
            subprocess.run(['docker', 'rm', '-f', *ids], env=env, check=True, timeout=30)
        if subprocess.check_output(query, env=env, timeout=15, text=True).strip():
            raise ValueError('Recorded Compose project still has containers: ' + project)
        if record.name != 'verifier-compose-project.json':
            continue
        volumes = subprocess.check_output([
            'docker', 'volume', 'ls', '-q', '--filter', 'label=com.docker.compose.project=' + project,
            '--filter', 'label=com.docker.compose.volume=exchange'], env=env, timeout=15, text=True).split()
        exchange = project + '_exchange'
        if exchange in volumes:
            subprocess.run(['docker', 'volume', 'rm', exchange], env=env, check=True, timeout=30)


def execute(output, manifest, *, build=True):
    if importlib.metadata.version("harbor") != HARBOR_VERSION:
        raise ValueError("Install the pinned Harbor version")
    env = docker_environment()
    env.update(PYTHONPATH=str(output / "inputs/infrastructure"), PYTHONDONTWRITEBYTECODE="1")
    oauth = manifest['model'].startswith("openai-codex/")
    if oauth:
        env["PI_EVAL_HOST_PI"] = shutil.which("pi")
        env["PI_EVAL_HOST_AGENT_DIR"] = str(Path(os.environ.get("PI_CODING_AGENT_DIR", Path.home() / ".pi/agent")).resolve())
    else:
        env["OPENAI_API_KEY"] = os.environ["OPENAI_API_KEY"]
    host_tmp = output / "host-tmp"
    host_tmp.mkdir()
    env["TMPDIR"] = str(host_tmp)
    # Docker's embedded DNS forwarding can be blocked by the upstream sidecar.
    # Freeze only the already-allowed inference hostname, in both namespaces.
    # No additional egress or DNS destination is permitted.
    address = socket.getaddrinfo(manifest['inference_host'], 443, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
    manifest['inference_address'] = address
    restrictions = json.loads((output / 'restrictions.json').read_text())
    restrictions['services']['harbor-docker-egress-control-sidecar'] = {
        'extra_hosts': [manifest['inference_host'] + ':' + address]}
    save(output / 'restrictions.json', restrictions)
    manifest['restrictions_sha256'] = digest(output / 'restrictions.json')
    env['EVAL_INFERENCE_ADDRESS'] = address
    inherited = []
    if not build and manifest['schema_version'] == 4:
        from evals.runner.continuation import carried
        inherited = carried(output, manifest, json.loads((output / 'approval.json').read_text()))
    report = {'results': list(inherited), 'errors': []}
    save(output / 'report.json', report)
    if build:
        with prebuild(output, "runtime-build.log", case=None, roles=["runtime"]):
            build_runtime(output, manifest, env)
        build_task_images(output, manifest, env)
        build_sidecar(output, manifest, env)
    save(output / 'manifest.json', manifest)
    env["NMB_EVAL_SIDECAR_IMAGE"] = manifest["sidecar_image"]
    harbor = str(Path(sys.executable).parent / "harbor")
    for index, row in enumerate(manifest['matrix'][len(inherited):], start=len(inherited)):
        job = f"run-{index}-{manifest['owner'][:8]}"
        env["EVAL_PI_MODE"] = manifest["pi_mode"]
        if manifest['schema_version'] == 4:
            from evals.runner.suite import trial_config
            config = output / 'trial-config.json'
            save(config, trial_config(output, manifest, row))
            env['EVAL_SUITE_CONFIG'] = str(config)
        elif row['condition'] == 'stock':
            env['EVAL_STOCK'] = manifest['thinking']
        else:
            env["EVAL_GUIDANCE_FILE"] = str(output / (row["condition"] + ".md"))
            env["EVAL_GUIDANCE_TARGET"] = manifest["guidance_target"]
            env["EVAL_GUIDANCE_SKILL_HEADER"] = manifest.get('guidance_skill_header') or ''
        pins = manifest["image_pins"][row["case"]]
        env["NMB_EVAL_IMAGE_PINS"] = json.dumps(pins)
        command = [harbor, "run", "--path", str(output / "tasks" / row["condition"] / row["case"]),
            "--agent", "evals.runner.agent:SandboxedPi", "--model", manifest['model'],
            "--agent-kwarg", "skip_install=true", "--agent-kwarg", f"version={manifest['pi_version']}",
            "--agent-kwarg", f"thinking={manifest['thinking']}",
            "--agent-kwarg", f"max_turns={manifest['max_turns']}",
            "--agent-env", "PI_TELEMETRY=0", "--agent-env", "PI_SKIP_VERSION_CHECK=1",
            "--n-attempts", "1", "--n-concurrent", "1", "--max-retries", "0",
            "--jobs-dir", str(output / "jobs"), "--job-name", job,
            "--env", PINNED_ENVIRONMENT, "--extra-docker-compose", str(output / "restrictions.json")]
        if manifest['schema_version'] == 4:
            command += ['--agent-env', 'PI_MANAGED_CHILD_EVIDENCE_DIR=/logs/agent/auxiliary',
                        '--agent-env', 'PI_MANAGED_CHILD_MODEL=' + manifest['roles']['session-naming']['model']]
        pending = {**row, 'status': 'incomplete', 'job_name': job,
                   'error': 'Started; no validated terminal evidence collected'}
        report['errors'].append(pending)
        save(output / 'report.json', report)
        seal(output)
        try:
            with (output / f"{job}.log").open("w") as log:
                run_harbor(command, env, log)
            report["results"].append(collect(output / "jobs" / job, row, pins, manifest["sidecar_image"]))
        except BaseException as error:
            pending['error'] = type(error).__name__ + ': ' + str(error)
            try:
                stop_trial_containers(output / 'jobs' / job, env)
            except Exception as cleanup_error:
                pending['error'] += '; container cleanup failed: ' + str(cleanup_error)
                print(pending['error'], file=sys.stderr)
            finally:
                save(output / "report.json", report)
                save(output / "summary.json", summarize(report["results"]))
                seal(output)
            raise
        report['errors'].remove(pending)
        save(output / "report.json", report)
        save(output / "summary.json", summarize(report["results"]))
        seal(output)
    if any(row['status'] == 'ungraded' for row in report['results']):
        raise SystemExit('Run is incomplete: ungraded trials need review; preserve all evidence')
    if any(not row["passed"] for row in report["results"] if row["condition"] == "current"):
        raise SystemExit("Current guidance failed; preserve all evidence")


if __name__ == "__main__":
    main()
