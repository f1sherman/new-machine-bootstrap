"""Record the actual Docker image before Harbor hands the container to either role."""
import asyncio
import json
import os
from pathlib import PurePosixPath

from harbor.environments.docker.docker import DockerEnvironment, _sanitize_docker_compose_project_name

from evals.runner.run import is_image_id, save


class PinnedDocker(DockerEnvironment):
    async def _ensure_egress_control_sidecar_image_built(self):
        image = os.environ.get("NMB_EVAL_SIDECAR_IMAGE")
        if not is_image_id(image):
            raise ValueError("Missing immutable egress sidecar pin")
        if await self._inspect("image", image, "{{.Id}}") != image:
            raise ValueError("Pinned egress sidecar is not available locally")
        self._env_vars.egress_control_sidecar_image_name = image

    async def start(self, force_build: bool):
        mode = self.network_policy.network_mode.value
        role = {"allowlist": "candidate", "no-network": "verifier"}[mode]
        pins = json.loads(os.environ['NMB_EVAL_IMAGE_PINS'])
        expected = pins[role]
        if force_build or not is_image_id(expected) or self.task_env_config.docker_image != expected:
            raise ValueError(f"{role} must start with its pinned image ID, without rebuild")
        if await self._inspect("image", expected, "{{.Id}}") != expected:
            raise ValueError(f"{role} pinned image is not available locally")

        # The trial root is not mounted in the untrusted containers. Record
        # the project before Compose can create any containers.
        save(self.trial_paths.trial_dir / f"{role}-compose-project.json",
             _sanitize_docker_compose_project_name(self.session_id))
        await super().start(force_build=False)
        if role == 'verifier':
            proof = await self._isolated_service('main', expected)
            if 'command' in pins:
                proof['command'] = await self._isolated_service('command', pins['command'])
            save(self.trial_paths.trial_dir / 'verifier-image.json', dict(proof, policy=mode))
            return
        actual, container, network = await self._inspect_service('main')
        sidecar, sidecar_container, _ = await self._inspect_service(self._EGRESS_CONTROL_SERVICE_NAME)
        save(self.trial_paths.trial_dir / f"{role}-image.json",
             {"image": actual, "container": container, "network": network, "policy": mode,
              "sidecar_image": sidecar, "sidecar_container": sidecar_container})
        if actual != expected:
            raise ValueError(f"{role} image mismatch: expected {expected}, got {actual}")
        if sidecar != os.environ["NMB_EVAL_SIDECAR_IMAGE"] or network != f"container:{sidecar_container}":
            raise ValueError(f"{role} egress sidecar image or namespace mismatch")

    async def upload_file(self, source_path, target_path):
        if self.network_policy.network_mode.value != 'no-network':
            return await super().upload_file(source_path, target_path)
        target = PurePosixPath(target_path)
        await self._extract_artifact(target.parent, self._platform._tar_file(source_path, target.name))

    async def upload_dir(self, source_dir, target_dir):
        if self.network_policy.network_mode.value != 'no-network' or str(target_dir) == '/tests':
            return await super().upload_dir(source_dir, target_dir)
        await self._extract_artifact(target_dir, self._platform._tar_dir_contents(source_dir), empty=True)

    async def _extract_artifact(self, directory, archive, *, empty=False):
        # Docker cp makes artifacts root-owned. Extract Harbor's sanitized
        # inputs as worker so private files stay readable and Git graders can
        # replace untrusted config. Refuse a partial directory reset.
        script = 'mkdir -p "$1"; cd "$1"; '
        if empty:
            script += 'remaining=$(find . -mindepth 1 -print -quit); test -z "$remaining"; '
        script += 'exec tar --no-same-owner -xf -'
        await self._run_docker_compose_command(
            ['exec', '-T', '-u', 'worker', 'main', 'sh', '-ec', script, 'upload', str(directory)],
            check=True, stdin_data=archive)

    async def _isolated_service(self, service, expected):
        image, container, network = await self._inspect_service(service)
        info = json.loads(await self._inspect('container', container, '{{json .}}'))
        user = info['Config']['User']
        host = info['HostConfig']
        if (host['Privileged'] or host['CapAdd'] or 'ALL' not in host['CapDrop']
                or 'no-new-privileges:true' not in host['SecurityOpt']):
            raise ValueError(f'{service} has unexpected privileges')
        if service == 'command' and [m['Destination'] for m in info['Mounts']] != ['/exchange']:
            raise ValueError('Unexpected command container mount')
        if image != expected or network != 'none' or user != 'worker':
            raise ValueError(f'{service} must use its pinned image as worker with networking disabled')
        return dict(image=image, container=container, network=network, user=user)

    async def _inspect_service(self, service):
        ps = await self._run_docker_compose_command(["ps", "-q", service])
        containers = (ps.stdout or "").split()
        if len(containers) != 1:
            raise ValueError(f"Expected exactly one live container for {service}")
        return (await self._inspect(
            "container", containers[0], "{{.Image}} {{.Id}} {{.HostConfig.NetworkMode}}"
        )).split()

    async def _inspect(self, kind, target, format_string):
        command = self.runtime().engine_cmd(kind, "inspect", "--format", format_string, target)
        process = await asyncio.create_subprocess_exec(*command, stdout=asyncio.subprocess.PIPE,
                                                       stderr=asyncio.subprocess.DEVNULL)
        try:
            output, _ = await process.communicate()
        finally:
            if process.returncode is None:
                process.kill()
                await process.wait()
        if process.returncode:
            raise ValueError(f"Docker could not inspect {kind} {target}")
        return output.decode().strip()
