from contextlib import AsyncExitStack
from tempfile import NamedTemporaryFile
from pathlib import Path

from higgsfield.internal.cfg import AppConfig
import asyncssh



docker_install_script = '''/bin/bash -c "$(curl -fsSL https://gist.githubusercontent.com/arpanetus/1c1210b9e432a04dcfb494725a407a70/raw/5d47baa19b7100261a2368a43ace610528e0dfa2/install.sh)"'''

def invoker_install_script(tag: str) -> str:
    return f"""wget https://github.com/higgsfield-ai/invoker/releases/download/{tag}/invoker-{tag}-linux-amd64.tar.gz && \
        tar -xvf invoker-{tag}-linux-amd64.tar.gz && \
        sudo mv invoker /usr/bin/invoker && \
        rm invoker-{tag}-linux-amd64.tar.gz"""


def deploy_key_script(key: str, project_name: str, deploy_key_string: str):
    return f"""sudo mkdir -p ~/.ssh && \
    echo "{key}" > ~/.ssh/{project_name}-github-deploy.key && \
    chmod 600 ~/.ssh/{project_name}-github-deploy.key && \
    sudo touch ~/.ssh/config && \
    sudo chmod 644 ~/.ssh/config && \
    echo "{deploy_key_string}" | sudo tee -a ~/.ssh/config
    """


class Setup:
    def __init__(
        self,
        app_config: AppConfig,
        project_path: Path,
        invoker_tag: str,
    ):
        reason = app_config.is_valid()
        if reason is not None:
            raise ValueError(reason)
        if not app_config.hosts or any(not host for host in app_config.hosts):
            raise ValueError("Configure at least one non-empty remote host")

        self.app_config = app_config
        self.project_path = project_path
        self.invoker_tag = invoker_tag
        self.key_path = None

    def create_ssh_key_file(self):
        with NamedTemporaryFile(mode="w", encoding="utf-8", delete=False) as key_file:
            self.key_path = Path(key_file.name)
            key_file.write(self.app_config.key)

    def finish(self):
        if self.key_path is not None:
            self.key_path.unlink(missing_ok=True)

    async def connect(self, stack):
        connections = []
        for host in self.app_config.hosts:
            connection = await stack.enter_async_context(
                asyncssh.connect(
                    host,
                    port=self.app_config.port,
                    username=self.app_config.user,
                    client_keys=[str(self.key_path)],
                )
            )
            connections.append((host, connection))
        return connections

    async def run_on_nodes(self, connections, stage, command):
        print(stage)
        for host, connection in connections:
            try:
                await connection.run(command, check=True)
            except asyncssh.ProcessError:
                raise RuntimeError(f"{stage} failed on {host}") from None

    def _build_deploy_key_string(self):
        return f"Host github.com-{self.app_config.name}\n\tHostName github.com\n\tIdentityFile ~/.ssh/{self.app_config.name}-github-deploy.key\n\tIdentitiesOnly yes\n\tStrictHostKeyChecking no\n\tUserKnownHostsFile=/dev/null\n\tLogLevel=ERROR\n"

    async def setup_nodes(self):
        name = self.app_config.name
        deploy_key_path = Path.home() / ".ssh" / "higgsfield" / f"{name}-github-deploy.key"
        key_script = deploy_key_script(
            deploy_key_path.read_text(), name, self._build_deploy_key_string()
        )
        async with AsyncExitStack() as stack:
            connections = await self.connect(stack)
            await self.run_on_nodes(connections, "Installing Docker", docker_install_script)
            await self.run_on_nodes(
                connections, "Installing invoker", invoker_install_script(self.invoker_tag)
            )
            await self.run_on_nodes(connections, "Installing deploy key", key_script)

        async with AsyncExitStack() as stack:
            connections = await self.connect(stack)
            await self.run_on_nodes(
                connections, "Pulling base Docker image", "docker pull higgsfield/pytorch:latest"
            )

        print("Remote nodes are ready to run experiments.")
