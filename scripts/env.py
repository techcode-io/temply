from scripts.binds import PreCommit


def configure() -> None:
    PreCommit().install()
