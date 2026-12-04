"""CLI-level tests. They check exit codes, the demo path and that doctor never prints secret values."""

from agentforge.cli import main

SECRET_SERPER = "TEST-ONLY-SERPER-VALUE-42"
SECRET_MISTRAL = "TEST-ONLY-MISTRAL-VALUE-99"


def test_doctor_never_prints_secret_values(clean_env, tmp_path, capsys):
    clean_env.setenv("SERPER_API_KEY", SECRET_SERPER)
    clean_env.setenv("MISTRAL_API_KEY", SECRET_MISTRAL)
    clean_env.setenv("LLM_PROVIDER", "mistral")
    clean_env.setenv("LLM_MODEL", "mistral-small-latest")
    clean_env.setenv("AGENTFORGE_OUTPUT_DIR", str(tmp_path / "out"))
    main(["doctor"])
    out = capsys.readouterr().out
    assert SECRET_SERPER not in out
    assert SECRET_MISTRAL not in out
    assert "SERPER_API_KEY" in out
    assert "set" in out


def test_doctor_reports_missing_live_settings(clean_env, tmp_path, capsys):
    clean_env.setenv("AGENTFORGE_OUTPUT_DIR", str(tmp_path / "out"))
    code = main(["doctor"])
    out = capsys.readouterr().out
    assert code == 1
    assert "SERPER_API_KEY" in out and "not set" in out


def test_live_research_refuses_to_run_without_configuration(clean_env, tmp_path, capsys):
    clean_env.setenv("AGENTFORGE_OUTPUT_DIR", str(tmp_path / "out"))
    code = main(["research", "--topic", "A sufficiently long research question here"])
    err = capsys.readouterr().err
    assert code == 2
    assert "Live mode is not configured" in err
    assert "SERPER_API_KEY" in err
    assert not (tmp_path / "out").exists()  # nothing written when live mode is refused


def test_demo_command_runs_and_labels_output(clean_env, tmp_path, capsys):
    out_dir = tmp_path / "demo-out"
    code = main(["demo", "--output", str(out_dir)])
    out = capsys.readouterr().out
    assert code == 0
    assert "DEMO MODE" in out
    assert (next(out_dir.iterdir()) / "report.md").is_file()


def test_research_rejects_short_question(clean_env, tmp_path, capsys):
    clean_env.setenv("AGENTFORGE_OUTPUT_DIR", str(tmp_path))
    code = main(["research", "--topic", "short"])
    assert code == 2
    assert "at least 10 characters" in capsys.readouterr().err
