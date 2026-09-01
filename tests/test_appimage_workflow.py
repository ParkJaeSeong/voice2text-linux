from pathlib import Path


def test_workflow_uploads_named_appimage_artifact():
    workflow = Path(".github/workflows/appimage.yml").read_text()

    assert "workflow_dispatch:" in workflow
    assert "ubuntu-22.04" in workflow
    assert "actions/upload-artifact" in workflow
    assert "Voice2Text-x86_64.AppImage" in workflow


def test_readme_documents_model_free_appimage_usage():
    readme = Path("README.md").read_text(encoding="utf-8")

    assert "AppImage" in readme
    assert "chmod +x" in readme
    assert "libfuse2t64" in readme
    assert "모델" in readme
