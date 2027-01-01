# SPDX-License-Identifier: GPL-2.0-or-later
"""Lab-only transaction coordinator. Does not grant OS privileges."""
import fcntl
import os
import subprocess


class Transaction:
    """One visible test prompt owns an isolated worker and a private lease."""
    def __init__(self, lease_path, worker, *, eligible):
        self.worker = tuple(worker)
        self.lease_path = lease_path
        self.eligible = eligible
        self.lease = None
        self.child = None
        self.open = False
        self.result = None
        self.cleanup_pending = False

    def __enter__(self):
        if self.open or self.result is not None:
            raise RuntimeError("transaction is single-use")
        self.open = True
        if not self.eligible:
            return self
        try:
            self.lease = os.open(self.lease_path, os.O_CREAT | os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
            fcntl.flock(self.lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.child = subprocess.Popen(self.worker, stdin=subprocess.DEVNULL,
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                          start_new_session=True)
        except OSError:
            self._stop()
        return self

    def finger_ready(self):
        if not self.open or self.child is None:
            return False
        rc = self.child.poll()
        if rc is None:
            return False
        if rc != 0:
            self._stop()
            return False
        return True

    def finger(self):
        if self.finger_ready():
            return self._finish("finger")
        return None

    def password(self, verified):
        if self.open and verified:
            return self._finish("password")
        return None

    def cancel(self):
        if self.open:
            return self._finish("cancel")
        return self.result

    def _finish(self, result):
        self.open = False
        self.result = result
        self._stop()
        return result

    def _stop(self):
        try:
            if self.child is not None:
                if self.child.poll() is None:
                    self.child.terminate()
                    try:
                        self.child.wait(timeout=0.15)
                    except subprocess.TimeoutExpired:
                        self.child.kill()
                        try:
                            self.child.wait(timeout=0.15)
                        except subprocess.TimeoutExpired:
                            # Uninterruptible worker: return result promptly,
                            # retain the lease until owner calls poll_cleanup.
                            self.cleanup_pending = True
                            return
                self.child = None
                self.cleanup_pending = False
        finally:
            if self.lease is not None and not self.cleanup_pending:
                os.close(self.lease)
                self.lease = None

    def poll_cleanup(self):
        if self.cleanup_pending and self.child.poll() is not None:
            self.cleanup_pending = False
            self._stop()
        return not self.cleanup_pending

    def __exit__(self, *exc):
        self.cancel()
