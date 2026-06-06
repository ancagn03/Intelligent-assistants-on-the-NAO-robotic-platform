from config import (
    NAO_IP,
    NAO_PASSWORD,
    NAO_QI_PORT,
    NAO_REMOTE_AUDIO_PATH,
    NAO_SSH_PORT,
    NAO_USERNAME,
)


def _play_audio_via_ssh(remote_path: str) -> None:
    import paramiko

    ssh_client = paramiko.SSHClient()
    ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh_client.connect(
        NAO_IP,
        port=NAO_SSH_PORT,
        username=NAO_USERNAME,
        password=NAO_PASSWORD,
        timeout=10,
    )

    command = f"aplay -q '{remote_path}'"
    stdin, stdout, stderr = ssh_client.exec_command(command)
    exit_status = stdout.channel.recv_exit_status()
    ssh_client.close()

    if exit_status != 0:
        message = stderr.read().decode("utf-8", errors="ignore").strip()
        raise RuntimeError(
            f"SSH playback failed with status {exit_status}: {message}"
        )


def play_audio(remote_path: str = NAO_REMOTE_AUDIO_PATH) -> None:
    try:
        from naoqi import ALProxy

        audio_player = ALProxy("ALAudioPlayer", NAO_IP, NAO_QI_PORT)
        file_id = audio_player.loadFile(remote_path)
        audio_player.play(file_id)
    except ImportError:
        print("[WARN] naoqi module unavailable, falling back to SSH playback.")
        _play_audio_via_ssh(remote_path)
    except Exception as exc:
        print(f"[WARN] ALProxy playback failed: {exc}. Falling back to SSH playback.")
        _play_audio_via_ssh(remote_path)
