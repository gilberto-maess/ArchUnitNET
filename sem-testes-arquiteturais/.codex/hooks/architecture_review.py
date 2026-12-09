"""Solicita revisão arquitetural quando o turno altera a solução da demo."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


PROJECT = Path(__file__).resolve().parents[2]
PROJECT_EXTENSIONS = {".cs", ".csproj", ".props", ".targets", ".sln", ".slnx"}

REVIEW = """Conclua a revisão arquitetural de sem-testes-arquiteturais antes de encerrar.
Inicie o subagente personalizado architecture-reviewer, definido em
sem-testes-arquiteturais/.codex/agents/architecture-reviewer.toml, e aguarde seu parecer.
Peça uma revisão completa das quatro regras no código atual da demo.
Se houver violações confirmadas, aplique as correções em sem-testes-arquiteturais,
inclusive para violações intencionais que já existiam. Preserve o comportamento
funcional da API e as alterações do usuário. Rode dotnet test na solução
sem-testes-arquiteturais/Tickets.slnx e peça ao architecture-reviewer para reavaliar
o código corrigido. Repita a correção e a validação enquanto houver achados
confirmados que possam ser resolvidos. Informe o parecer final, as correções e o
resultado dos testes. Se algum passo estiver bloqueado, relate o que ficou pendente."""


def project_fingerprint():
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "."],
        cwd=PROJECT,
    )
    fingerprint = hashlib.sha256()
    for name in sorted(set(paths.split(b"\0")) - {b""}):
        path = PROJECT / os.fsdecode(name)
        if path.suffix not in PROJECT_EXTENSIONS:
            continue
        try:
            content = os.fsencode(path.readlink()) if path.is_symlink() else path.read_bytes()
        except FileNotFoundError:
            continue
        fingerprint.update(name + b"\0")
        fingerprint.update(hashlib.sha256(content).digest())
    return fingerprint.hexdigest()


def main():
    event = json.load(sys.stdin)
    cwd = Path(event["cwd"]).resolve()
    if cwd != PROJECT.parent and not cwd.is_relative_to(PROJECT):
        return

    turn = json.dumps([str(PROJECT), event["session_id"], event["turn_id"]])
    key = hashlib.sha256(turn.encode()).hexdigest()
    snapshot = Path(tempfile.gettempdir()) / f"tickets-architecture-{key}"
    event_name = event["hook_event_name"]

    if event_name == "Interrupt" or event.get("permission_mode") == "plan":
        snapshot.unlink(missing_ok=True)
        return

    if event_name == "UserPromptSubmit":
        fingerprint = project_fingerprint()
        with tempfile.NamedTemporaryFile(dir=snapshot.parent, delete=False) as temporary:
            temporary.write(fingerprint.encode())
        Path(temporary.name).replace(snapshot)
        return

    if event_name != "Stop":
        return

    try:
        before = snapshot.read_text()
    except FileNotFoundError:
        return
    finally:
        snapshot.unlink(missing_ok=True)

    if not event.get("stop_hook_active") and project_fingerprint() != before:
        print(json.dumps({"decision": "block", "reason": REVIEW}, ensure_ascii=False))


if __name__ == "__main__":
    main()
