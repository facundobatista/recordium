# Copyright 2017 Facundo Batista
#
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License version 3, as published
# by the Free Software Foundation.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranties of
# MERCHANTABILITY, SATISFACTORY QUALITY, or FITNESS FOR A PARTICULAR
# PURPOSE.  See the GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License along
# with this program.  If not, see <http://www.gnu.org/licenses/>.
#
# For further info, check  https://github.com/facundobatista/recordium

import os
import tempfile
from unittest import TestCase, mock

from recordium import config

class TestConfig(TestCase):
    """Tests for config module."""

    def setUp(self):
        """Keep each configuration and its links in a private directory."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.filename = os.path.join(directory.name, 'recordium.cfg')
        filepath = mock.patch('recordium.config.FILEPATH', self.filename)
        filepath.start()
        self.addCleanup(filepath.stop)
        self.config_test = config._Config()

    def test_save_through_symlink(self):
        """Saving twice preserves a relative link and updates its target."""
        directory = os.path.dirname(self.filename)
        os.mkdir(os.path.join(directory, 'settings'))
        relative = os.path.join('settings', 'actual.cfg')
        target = os.path.join(directory, relative)
        try:
            os.symlink(relative, self.filename)
        except OSError as exc:
            if getattr(exc, 'winerror', None) == 1314:
                self.skipTest('Creating symbolic links requires additional privileges')
            raise

        for value in (60, 90):
            self.config_test.POLLING_TIME = value
            self.config_test.save()
            self.assertTrue(os.path.islink(self.filename))
            self.assertEqual(os.readlink(self.filename), relative)
            with mock.patch('recordium.config.FILEPATH', target):
                self.assertEqual(config._Config().POLLING_TIME, value)

    def test_failed_save_can_be_retried(self):
        """A failed replacement leaves the previous config intact."""
        self.config_test.POLLING_TIME = 60
        self.config_test.save()
        self.config_test.POLLING_TIME = 90
        with mock.patch('recordium.utils.os.replace', side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                self.config_test.save()
        self.assertEqual(config._Config().POLLING_TIME, 60)
        self.assertEqual(os.listdir(os.path.dirname(self.filename)), ['recordium.cfg'])
        self.config_test.save()
        self.assertEqual(config._Config().POLLING_TIME, 90)

    def test_set(self):
        """Basic test: setting and getting a key."""
        newvalue = 15784651
        assert self.config_test.POLLING_TIME != newvalue
        self.config_test.POLLING_TIME = newvalue
        self.assertEqual(self.config_test.POLLING_TIME, newvalue)

    def test_attribute_error(self):
        """Try to access a non-existent attribute to raise an error."""
        try:
            self.config_test.SARASA = 1
        except AttributeError:
            pass
        else:
            self.assertTrue(False, "shouldn't access non-existent attribute")

    def test_create_hidden_attr(self):
        """Try to create a non-existent hidden attribute to check if pass."""
        try:
            self.config_test._new = 1
        except AttributeError:
            self.assertTrue(False, "if the new attribute is hidden, it should be created")

    def test_add_new_config(self):
        """Add a new config, using some that is None by default, & check if it will be saved."""
        assert self.config_test.USER_ALLOWED is None
        assert self.config_test._needs_save == 0

        self.config_test.USER_ALLOWED = None    # force value, equal to default

        self.assertNotEqual(self.config_test._needs_save, 0, "It has to be flagged to be saved")

    def test_overwritting_default_None_value(self):
        """Overwritten a default value with None, testing if it is saved."""
        old_default = self.config_test.POLLING_TIME
        assert old_default is not None

        self.config_test.POLLING_TIME = None
        self.config_test.save()

        cfg = config._Config()
        self.assertEqual(cfg.POLLING_TIME, None)

    def test_save(self):
        """Save a new configuration and reopen the file to test saving."""
        newvalue = "libertad"

        assert self.config_test.USER_ALLOWED != newvalue
        self.config_test.USER_ALLOWED = newvalue
        self.config_test.save()

        cfg = config._Config()
        self.assertEqual(cfg.USER_ALLOWED, newvalue)



