from config import NAO_IP, NAO_PASSWORD, NAO_SSH_PORT, NAO_USERNAME


# Greeting spoken by the robot at startup (synthesized with Azure TTS in Romanian).
_GREETING = "Bună! Sunt asistentul tău educațional. Spune-mi cu ce te pot ajuta, te rog."


def _stand_up_via_ssh() -> None:
    """Wake the robot and bring it to a standing posture over SSH."""
    import paramiko

    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(
        NAO_IP,
        port=NAO_SSH_PORT,
        username=NAO_USERNAME,
        password=NAO_PASSWORD,
        timeout=15,
    )

    # qicli is not always on the PATH of a non-interactive SSH shell, so we
    # locate it once and reuse the resolved path for every call.
    qicli = _resolve_qicli(ssh)

    try:
        # 0. Disable Autonomous Life so it doesn't override our posture commands.
        #    Not fatal if it fails (some setups don't expose it).
        try:
            _ssh_run(ssh, f"{qicli} call ALAutonomousLife.setState disabled")
        except RuntimeError as exc:
            print(f"[INFO] Could not disable Autonomous Life (continuing): {exc}")

        # 1. Wake up: enables motors and sets stiffness.
        _ssh_run(ssh, f"{qicli} call ALMotion.wakeUp")

        # 2. Stand up to a full upright posture.
        _ssh_run(ssh, f"{qicli} call ALRobotPosture.goToPosture Stand 0.6")
    finally:
        ssh.close()


def _speak_greeting_via_azure() -> None:
    """Synthesize the greeting in Romanian with Azure TTS and play it on NAO."""
    import tempfile

    from audio.azure_tts import synthesize_text_to_file
    from nao.audio_player import play_audio
    from nao.file_transfer import send_file_to_nao

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        local_wav = tmp.name

    audio_file = synthesize_text_to_file(_GREETING, local_wav)
    if not audio_file:
        raise RuntimeError("Azure TTS did not produce a greeting audio file.")

    remote_path = send_file_to_nao(audio_file)
    play_audio(remote_path)


def _resolve_qicli(ssh) -> str:
    """Return a usable qicli path on the robot, trying PATH then known locations."""
    candidates = [
        "qicli",
        "/opt/aldebaran/bin/qicli",
        "/usr/bin/qicli",
        "/home/nao/.local/bin/qicli",
    ]
    for candidate in candidates:
        stdin, stdout, stderr = ssh.exec_command(f"command -v {candidate}")
        if stdout.channel.recv_exit_status() == 0:
            resolved = stdout.read().decode("utf-8", errors="ignore").strip()
            if resolved:
                return resolved
    raise RuntimeError(
        "qicli not found on the robot (checked PATH and /opt/aldebaran/bin). "
        "Is this a NAOqi robot reachable over SSH?"
    )


def _ssh_run(ssh, command: str) -> str:
    """Run a remote command, raising RuntimeError with stderr on failure."""
    stdin, stdout, stderr = ssh.exec_command(command)
    exit_status = stdout.channel.recv_exit_status()
    out = stdout.read().decode("utf-8", errors="ignore").strip()
    err = stderr.read().decode("utf-8", errors="ignore").strip()

    if exit_status != 0:
        detail = err or out or "no output"
        raise RuntimeError(f"Remote command failed ({exit_status}): {command} -> {detail}")

    return out


def stand_up_and_greet() -> None:
    """Make NAO wake up and stand via SSH, then greet in Romanian via Azure TTS."""
    try:
        print("[INFO] NAO startup: wake up and stand via SSH ...")
        _stand_up_via_ssh()
    except Exception as exc:
        print(f"[WARN] NAO stand-up failed: {exc}")

    try:
        print("[INFO] NAO startup: greeting in Romanian via Azure TTS ...")
        _speak_greeting_via_azure()
    except Exception as exc:
        print(f"[WARN] NAO greeting playback failed: {exc}")
