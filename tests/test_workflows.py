"""Check the release contract for both deployment architectures."""

from pathlib import Path
import unittest


WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"


class WorkflowTests(unittest.TestCase):
    def test_both_images_publish_both_platforms_under_the_release_tag(self):
        for app in ("rainbgone", "vodder-view"):
            with self.subTest(app=app):
                workflow = (WORKFLOWS / f"build-{app}.yml").read_text()
                self.assertLess(
                    workflow.index("docker/setup-qemu-action@"),
                    workflow.index("docker/setup-buildx-action@"),
                )
                builds = [
                    step.splitlines()
                    for step in workflow.split("\n      - ")
                    if "docker/build-push-action@" in step
                ]
                self.assertEqual(len(builds), 2)
                for build in builds:
                    inputs = [line.strip() for line in build]
                    self.assertIn("platforms: linux/amd64,linux/arm64", inputs)
                    self.assertIn("push: true", inputs)
                for component in ("backend", "frontend"):
                    tag = "${{ env.IMAGE_PREFIX }}-" + component + ":${{ env.RELEASE }}"
                    self.assertIn(f"tags: {tag}", workflow)
