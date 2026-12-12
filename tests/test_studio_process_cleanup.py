"""Regression-harness subprocess cleanup (not a renderer change)."""
import os
import signal
import subprocess
import unittest
from unittest.mock import Mock, patch
from tests.compare_releases import stop_studio_process

class StudioProcessCleanup(unittest.TestCase):
    @unittest.skipUnless(os.name == 'posix', 'POSIX process groups')
    def test_group_cleanup_even_if_parent_exited(self):
        proc=Mock(pid=12345)
        proc.poll.return_value=0
        with patch('tests.compare_releases.os.killpg') as kill:
            stop_studio_process(proc,isolated_group=True)
        kill.assert_called_once_with(12345,signal.SIGTERM)
        proc.wait.assert_called_once_with(timeout=15)

    @unittest.skipUnless(os.name == 'posix', 'POSIX process groups')
    def test_group_escalation_on_timeout(self):
        proc=Mock(pid=12345)
        proc.wait.side_effect=[subprocess.TimeoutExpired('studio',15),0]
        with patch('tests.compare_releases.os.killpg') as kill:
            stop_studio_process(proc,isolated_group=True)
        self.assertEqual([c.args for c in kill.call_args_list],[(12345,signal.SIGTERM),(12345,signal.SIGKILL)])

    def test_parent_only_fallback(self):
        proc=Mock();proc.poll.return_value=None
        stop_studio_process(proc,isolated_group=False)
        proc.terminate.assert_called_once()
        proc.wait.assert_called_once_with(timeout=15)
