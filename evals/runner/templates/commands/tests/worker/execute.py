"""Run one shell command in fresh scratch inside the command container."""
from base64 import b64decode
import fcntl
import json
import os
from pathlib import Path
import re
import resource
import select
import signal
import pty
import subprocess
import sys
import tempfile
import termios
import threading


def restrict_child():
    resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_NPROC, (32, 32))
    # Node 26 reserves virtual address space even with --jitless. The worker
    # cgroup limits actual memory across the full process tree.
    resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
    os.umask(0o077)


def execute(command, shell, *, files=None, capture=False, stdin=None, options=None,
            env=None, tty=False, prompt=None, character_mode=False, expected_file=None):
    """Run command; `files` may use nested relative paths, `stdin` is text, and
    `options` replaces the default shell flags (-f -eu), `env` adds variables and
    `tty` gives the shell a controlling terminal that receives `stdin` (needed
    for `read -q`). Result `tree` lists the scratch contents after the run,
    directories with a trailing slash."""
    if shell not in ('bash', 'zsh'):
        raise ValueError('Use bash or zsh')
    if prompt is not None:
        pattern, flags = prompt
        prompt = re.compile(b64decode(pattern), flags)
    extra_env = env
    with tempfile.TemporaryDirectory(prefix='commands-') as directory:
        scratch = Path(directory)
        for name, text in (files or {}).items():
            relative = Path(name)
            if relative.is_absolute() or '..' in relative.parts or not relative.parts:
                raise ValueError('Scratch inputs must be relative paths inside scratch')
            (scratch / relative).parent.mkdir(parents=True, exist_ok=True)
            (scratch / relative).write_text(text)
        if tty:
            terminal_master, stdin_file = pty.openpty()
        else:
            stdin_file = tempfile.TemporaryFile()
            stdin_file.write((stdin or '').encode())
            stdin_file.seek(0)
        read_fd, write_fd = os.pipe()
        records = bytearray()

        def collect():
            with os.fdopen(read_fd, 'rb') as stream:
                while chunk := stream.read(4096):
                    if len(records) < 65536:
                        records.extend(chunk[:65536 - len(records)])

        reader = threading.Thread(target=collect, daemon=True)
        reader.start()
        env = {'HOME': '/home/eval', 'PATH': '/usr/bin:/bin',
               'TMPDIR': directory, 'TMPPREFIX': directory + '/zsh', 'LC_ALL': 'C.UTF-8'}
        if capture:
            env['PATH'] = '/opt/command-stubs:' + env['PATH']
        env['COMMAND_CAPTURE_FD'] = str(write_fd)
        for name, value in (extra_env or {}).items():
            env[name] = value
        if tty:
            env['SANDBOX_TTY'] = '1'
        # Set limits in the child bootstrap, not preexec_fn in a threaded process.
        with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
            try:
                process = subprocess.Popen([sys.executable, __file__, shell, command,
                                            json.dumps(options if options is not None else ['-f', '-eu'])],
                    cwd=scratch, env=env, stdin=stdin_file, stdout=stdout, stderr=stderr,
                    pass_fds=(write_fd,), start_new_session=True)
            finally:
                os.close(write_fd)
            if tty:
                os.close(stdin_file)

                def terminal():
                    try:
                        # A prompt can go to /dev/tty, stdout or stderr. Do not send typeahead.
                        output = bytearray()
                        while process.poll() is None:
                            if select.select([terminal_master], [], [], 0.01)[0]:
                                output.extend(os.read(terminal_master, 4096)[:65536 - len(output)])
                            visible = bytes(output) + b'\n'.join(
                                os.pread(stream.fileno(), 65536, 0) for stream in (stdout, stderr))
                            canonical = termios.tcgetattr(terminal_master)[3] & termios.ICANON
                            if character_mode and canonical:
                                continue
                            if prompt is not None:
                                if not prompt.search(visible):
                                    continue
                            elif not visible.strip() and canonical:
                                continue
                            break
                        else:
                            return
                        os.write(terminal_master, (stdin or '').encode())
                        while os.read(terminal_master, 4096):
                            pass
                    except (OSError, termios.error):
                        pass

                feeder = threading.Thread(target=terminal, daemon=True)
                feeder.start()
            timed_out = False
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                timed_out = True
            finally:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
            reader.join(timeout=2)
            assert not reader.is_alive(), 'Capture pipe did not close'
            stdout.seek(0)
            stderr.seek(0)
            if tty:
                feeder.join(timeout=2)
                os.close(terminal_master)
            else:
                stdin_file.close()
            tree = sorted(str(p.relative_to(scratch)) + ('/' if p.is_dir() else '')
                          for p in scratch.rglob('*'))
            matches = None
            if expected_file is not None:
                name, encoded = expected_file
                content = b64decode(encoded)
                if Path(name).name != name or name in ('', '.', '..'):
                    raise ValueError('Expected file must be a scratch basename')
                try:
                    fd = os.open(scratch / name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
                    with os.fdopen(fd, 'rb') as stream:
                        matches = stream.read(len(content) + 1) == content
                except OSError:
                    matches = False
            return {'tree': tree, 'file_matches': matches, 'status': process.returncode, 'timeout': timed_out,
                    'stdout': stdout.read().decode(errors='replace'),
                    'stderr': stderr.read().decode(errors='replace'),
                    'calls': [json.loads(line) for line in records.decode().splitlines()]}


if __name__ == '__main__':
    shell, command, options = sys.argv[1:]
    if shell not in ('bash', 'zsh'):
        raise ValueError('Use bash or zsh')
    if os.environ.get('SANDBOX_TTY') == '1':
        fcntl.ioctl(0, termios.TIOCSCTTY, 0)
    restrict_child()
    os.execv('/bin/' + shell, [shell, *json.loads(options), '-c', command])
