"""
Test automation for scheduler and catch-up mechanism.

Run with: python3 test_scheduler.py
Or specific test: python3 test_scheduler.py TestScheduler.test_normal_execution
"""

import unittest
import json
import os
import sys
import time
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from state_manager import (
    get_last_execution_date,
    update_last_execution_date,
    get_missed_dates,
    acquire_lock,
    release_lock,
    STATE_FILE,
    LOCK_FILE
)


class TestScheduler(unittest.TestCase):
    """Test suite for automated scheduler and catch-up mechanism."""

    @classmethod
    def setUpClass(cls):
        """Set up test environment once for all tests."""
        cls.project_dir = os.path.dirname(os.path.abspath(__file__))
        cls.state_dir = os.path.join(cls.project_dir, "state")
        cls.backup_dir = os.path.join(cls.project_dir, "backup")
        cls.logs_dir = os.path.join(cls.project_dir, "logs")

        # Ensure directories exist
        os.makedirs(cls.state_dir, exist_ok=True)
        os.makedirs(cls.backup_dir, exist_ok=True)
        os.makedirs(cls.logs_dir, exist_ok=True)

        print("\n" + "="*60)
        print("Test Suite: Scheduler and Catch-up Mechanism")
        print("="*60)

    def setUp(self):
        """Set up before each test."""
        self.cleanup_state()

    def tearDown(self):
        """Clean up after each test."""
        # Keep state for inspection, but remove lock
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)

    def cleanup_state(self):
        """Remove state and lock files."""
        if os.path.exists(STATE_FILE):
            os.remove(STATE_FILE)
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)

    def set_last_execution_date(self, date_obj):
        """Helper to set last execution date in state file."""
        data = {
            'last_execution_date': date_obj.strftime("%Y-%m-%d"),
            'updated_at': datetime.now().isoformat()
        }
        Path(self.state_dir).mkdir(exist_ok=True)
        with open(STATE_FILE, 'w') as f:
            json.dump(data, f, indent=2)

    # ========================================================================
    # Test 1: Normal Execution (First Run)
    # ========================================================================

    def test_normal_execution(self):
        """Test normal execution on first run - should process today only."""
        print("\n" + "-"*60)
        print("Test 1: Normal Execution (First Run)")
        print("-"*60)

        # Ensure no state file exists
        self.assertFalse(os.path.exists(STATE_FILE), "State file should not exist initially")

        # Get missed dates (should be today only on first run)
        missed_dates = get_missed_dates()

        self.assertEqual(len(missed_dates), 1, "Should have exactly 1 date on first run")
        self.assertEqual(missed_dates[0], datetime.now().date(), "Should process today")

        print(f"✓ First run correctly identifies today: {missed_dates[0]}")

        # Simulate successful execution
        update_last_execution_date(datetime.now().date())

        # Verify state file was created
        self.assertTrue(os.path.exists(STATE_FILE), "State file should be created")

        # Verify state file content
        last_date = get_last_execution_date()
        self.assertEqual(last_date, datetime.now().date(), "State should match today")

        print(f"✓ State file created with date: {last_date}")
        print("✓ Test 1 PASSED")

    # ========================================================================
    # Test 2: Missed Single Day
    # ========================================================================

    def test_missed_single_day(self):
        """Test catch-up for single missed day."""
        print("\n" + "-"*60)
        print("Test 2: Missed Single Day")
        print("-"*60)

        yesterday = datetime.now().date() - timedelta(days=1)
        today = datetime.now().date()

        # Set last execution to yesterday
        self.set_last_execution_date(yesterday)
        print(f"Set last execution to: {yesterday}")

        # Get missed dates
        missed_dates = get_missed_dates()

        # Should catch up today only
        self.assertEqual(len(missed_dates), 1, "Should catch up 1 day")
        self.assertEqual(missed_dates[0], today, "Should catch up to today")

        print(f"✓ Correctly identified 1 missed day: {missed_dates[0]}")

        # Simulate successful processing
        update_last_execution_date(today)

        # Verify state updated
        last_date = get_last_execution_date()
        self.assertEqual(last_date, today, "State should be updated to today")

        print(f"✓ State updated to: {last_date}")
        print("✓ Test 2 PASSED")

    # ========================================================================
    # Test 3: Missed Multiple Days
    # ========================================================================

    def test_missed_multiple_days(self):
        """Test catch-up for multiple missed days (5 days)."""
        print("\n" + "-"*60)
        print("Test 3: Missed Multiple Days (5 days)")
        print("-"*60)

        five_days_ago = datetime.now().date() - timedelta(days=5)
        today = datetime.now().date()

        # Set last execution to 5 days ago
        self.set_last_execution_date(five_days_ago)
        print(f"Set last execution to: {five_days_ago}")

        # Get missed dates
        missed_dates = get_missed_dates()

        # Should have 5 dates to catch up
        self.assertEqual(len(missed_dates), 5, "Should catch up 5 days")

        # Verify dates are in correct order (oldest to newest)
        expected_dates = [
            five_days_ago + timedelta(days=i+1) for i in range(5)
        ]
        self.assertEqual(missed_dates, expected_dates, "Dates should be sequential")

        print(f"✓ Correctly identified 5 missed days:")
        for date in missed_dates:
            print(f"  - {date}")

        # Simulate processing each date
        for date in missed_dates:
            update_last_execution_date(date)
            current_state = get_last_execution_date()
            self.assertEqual(current_state, date, f"State should update to {date}")

        print(f"✓ State updated through all dates to: {get_last_execution_date()}")
        print("✓ Test 3 PASSED")

    # ========================================================================
    # Test 4: Already Up To Date
    # ========================================================================

    def test_already_up_to_date(self):
        """Test when already processed today - should have no missed dates."""
        print("\n" + "-"*60)
        print("Test 4: Already Up To Date")
        print("-"*60)

        today = datetime.now().date()

        # Set last execution to today
        self.set_last_execution_date(today)
        print(f"Set last execution to: {today}")

        # Get missed dates
        missed_dates = get_missed_dates()

        # Should have no dates to process
        self.assertEqual(len(missed_dates), 0, "Should have no missed dates")

        print("✓ Correctly identified no missed dates")
        print("✓ Test 4 PASSED")

    # ========================================================================
    # Test 5: Lock Mechanism
    # ========================================================================

    def test_lock_mechanism(self):
        """Test execution lock prevents concurrent runs."""
        print("\n" + "-"*60)
        print("Test 5: Lock Mechanism")
        print("-"*60)

        # Acquire first lock
        lock1 = acquire_lock()
        self.assertIsNotNone(lock1, "First lock should be acquired")
        print("✓ First lock acquired successfully")

        # Try to acquire second lock (should fail)
        lock2 = acquire_lock()
        self.assertIsNone(lock2, "Second lock should fail")
        print("✓ Second lock correctly blocked")

        # Release first lock
        release_lock(lock1)
        print("✓ First lock released")

        # Now second lock should work
        lock3 = acquire_lock()
        self.assertIsNotNone(lock3, "Lock should be acquired after release")
        print("✓ Lock acquired after previous release")

        # Clean up
        release_lock(lock3)
        print("✓ Test 5 PASSED")

    # ========================================================================
    # Test 6: State File Atomicity
    # ========================================================================

    def test_state_file_atomicity(self):
        """Test state file is updated atomically."""
        print("\n" + "-"*60)
        print("Test 6: State File Atomicity")
        print("-"*60)

        date1 = datetime.now().date() - timedelta(days=1)
        date2 = datetime.now().date()

        # Update state multiple times rapidly
        update_last_execution_date(date1)
        update_last_execution_date(date2)

        # Verify final state is consistent
        last_date = get_last_execution_date()
        self.assertEqual(last_date, date2, "State should reflect last update")

        # Verify state file is valid JSON
        with open(STATE_FILE, 'r') as f:
            data = json.load(f)
            self.assertIn('last_execution_date', data)
            self.assertIn('updated_at', data)

        print(f"✓ State file is valid JSON")
        print(f"✓ Final state: {last_date}")
        print("✓ Test 6 PASSED")

    # ========================================================================
    # Test 7: Date Range Calculation
    # ========================================================================

    def test_date_range_calculation(self):
        """Test various date range scenarios."""
        print("\n" + "-"*60)
        print("Test 7: Date Range Calculation")
        print("-"*60)

        today = datetime.now().date()

        # Test 1: Last execution = yesterday → catch up 1 day
        yesterday = today - timedelta(days=1)
        self.set_last_execution_date(yesterday)
        missed = get_missed_dates()
        self.assertEqual(len(missed), 1)
        self.assertEqual(missed[0], today)
        print(f"✓ Yesterday → Today: {len(missed)} day")

        # Test 2: Last execution = 3 days ago → catch up 3 days
        three_days_ago = today - timedelta(days=3)
        self.set_last_execution_date(three_days_ago)
        missed = get_missed_dates()
        self.assertEqual(len(missed), 3)
        print(f"✓ 3 days ago → Today: {len(missed)} days")

        # Test 3: Last execution = 10 days ago → catch up 10 days
        ten_days_ago = today - timedelta(days=10)
        self.set_last_execution_date(ten_days_ago)
        missed = get_missed_dates()
        self.assertEqual(len(missed), 10)
        print(f"✓ 10 days ago → Today: {len(missed)} days")

        # Test 4: Last execution = today → no catch up
        self.set_last_execution_date(today)
        missed = get_missed_dates()
        self.assertEqual(len(missed), 0)
        print(f"✓ Today → Today: {len(missed)} days")

        print("✓ Test 7 PASSED")

    # ========================================================================
    # Test 8: Concurrent Execution Prevention (Subprocess)
    # ========================================================================

    def test_concurrent_execution_subprocess(self):
        """Test concurrent execution prevention using subprocess."""
        print("\n" + "-"*60)
        print("Test 8: Concurrent Execution Prevention (Subprocess)")
        print("-"*60)

        # Create a simple test script that holds lock for 3 seconds
        test_script = """
import sys
import time
sys.path.insert(0, '{project_dir}')
from state_manager import acquire_lock, release_lock

lock = acquire_lock()
if lock:
    print("Lock acquired", flush=True)
    time.sleep(3)
    release_lock(lock)
    print("Lock released", flush=True)
    sys.exit(0)
else:
    print("Lock blocked", flush=True)
    sys.exit(1)
""".format(project_dir=self.project_dir)

        script_path = os.path.join(self.project_dir, "test_lock_holder.py")
        with open(script_path, 'w') as f:
            f.write(test_script)

        try:
            # Start first process
            proc1 = subprocess.Popen(
                [sys.executable, script_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            # Wait a bit for first process to acquire lock
            time.sleep(0.5)

            # Start second process (should be blocked)
            proc2 = subprocess.Popen(
                [sys.executable, script_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            # Wait for both to complete
            out1, err1 = proc1.communicate(timeout=5)
            out2, err2 = proc2.communicate(timeout=5)

            # First process should succeed
            self.assertEqual(proc1.returncode, 0, "First process should succeed")
            self.assertIn("Lock acquired", out1)
            print("✓ First process acquired lock")

            # Second process should be blocked
            self.assertEqual(proc2.returncode, 1, "Second process should fail")
            self.assertIn("Lock blocked", out2)
            print("✓ Second process was blocked")

            print("✓ Test 8 PASSED")

        finally:
            # Clean up test script
            if os.path.exists(script_path):
                os.remove(script_path)

    # ========================================================================
    # Test 9: State Persistence After Restart
    # ========================================================================

    def test_state_persistence(self):
        """Test state persists across 'restarts'."""
        print("\n" + "-"*60)
        print("Test 9: State Persistence")
        print("-"*60)

        test_date = datetime.now().date() - timedelta(days=2)

        # Write state
        update_last_execution_date(test_date)
        print(f"Wrote state: {test_date}")

        # Read state (simulating restart)
        last_date = get_last_execution_date()
        self.assertEqual(last_date, test_date, "State should persist")
        print(f"✓ State persisted: {last_date}")

        # Verify file exists and is readable
        self.assertTrue(os.path.exists(STATE_FILE))
        with open(STATE_FILE, 'r') as f:
            data = json.load(f)
            self.assertEqual(data['last_execution_date'], test_date.strftime("%Y-%m-%d"))

        print("✓ Test 9 PASSED")


class TestIntegration(unittest.TestCase):
    """Integration tests that exercise the full system."""

    def setUp(self):
        """Set up before each test."""
        self.cleanup_state()

    def tearDown(self):
        """Clean up after each test."""
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)

    def cleanup_state(self):
        """Remove state files."""
        if os.path.exists(STATE_FILE):
            os.remove(STATE_FILE)
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)

    # ========================================================================
    # Integration Test 1: Full Workflow Simulation
    # ========================================================================

    def test_full_workflow_simulation(self):
        """Simulate full workflow: first run, then catch up after 3 days."""
        print("\n" + "="*60)
        print("Integration Test: Full Workflow Simulation")
        print("="*60)

        # Day 1: First run
        print("\n--- Day 1: First Run ---")
        missed = get_missed_dates()
        self.assertEqual(len(missed), 1)
        update_last_execution_date(missed[0])
        print(f"✓ Processed: {missed[0]}")

        # Day 2-4: System down (no execution)
        print("\n--- Days 2-4: System Down (simulated) ---")
        print("No execution...")

        # Day 5: System back up, catch up 3 days
        print("\n--- Day 5: System Back Up ---")
        three_days_ago = datetime.now().date() - timedelta(days=3)

        # Manually set state to simulate 3 day gap
        data = {
            'last_execution_date': three_days_ago.strftime("%Y-%m-%d"),
            'updated_at': datetime.now().isoformat()
        }
        with open(STATE_FILE, 'w') as f:
            json.dump(data, f)

        missed = get_missed_dates()
        self.assertEqual(len(missed), 3, "Should catch up 3 days")
        print(f"✓ Detected {len(missed)} missed days")

        # Process each missed day
        for date in missed:
            print(f"  Processing: {date}")
            update_last_execution_date(date)

        # Verify up to date
        final_state = get_last_execution_date()
        self.assertEqual(final_state, datetime.now().date())
        print(f"✓ Caught up to: {final_state}")
        print("✓ Integration Test PASSED")


def run_specific_test(test_name):
    """Run a specific test by name."""
    suite = unittest.TestSuite()

    if '.' in test_name:
        # Specific test method
        suite.addTest(unittest.defaultTestLoader.loadTestsFromName(test_name))
    else:
        # All tests in a class
        if test_name == "TestScheduler":
            suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(TestScheduler))
        elif test_name == "TestIntegration":
            suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(TestIntegration))
        else:
            print(f"Unknown test: {test_name}")
            return

    runner = unittest.TextTestRunner(verbosity=2)
    runner.run(suite)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] not in ['-v', '--verbose']:
        # Run specific test
        test_name = sys.argv[1]
        run_specific_test(test_name)
    else:
        # Run all tests
        unittest.main(verbosity=2)
