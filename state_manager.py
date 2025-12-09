"""State management for tracking last successful execution."""
import json
from datetime import datetime, timedelta
from pathlib import Path
import fcntl  # Unix file locking

STATE_FILE = "state/last_execution.json"
LOCK_FILE = "state/execution.lock"


def ensure_state_directory():
    """Ensure state directory exists."""
    Path("state").mkdir(exist_ok=True)


def get_last_execution_date():
    """Get the last successfully processed date.

    Returns:
        datetime.date object or None if no previous execution
    """
    ensure_state_directory()

    if not Path(STATE_FILE).exists():
        return None

    try:
        with open(STATE_FILE, 'r') as f:
            data = json.load(f)
            date_str = data.get('last_execution_date')
            if date_str:
                return datetime.strptime(date_str, "%Y-%m-%d").date()
    except (json.JSONDecodeError, ValueError) as e:
        print(f"Warning: Could not read state file: {e}")

    return None


def update_last_execution_date(execution_date):
    """Update the last successfully processed date.

    Args:
        execution_date: datetime.date object
    """
    ensure_state_directory()

    data = {
        'last_execution_date': execution_date.strftime("%Y-%m-%d"),
        'updated_at': datetime.now().isoformat()
    }

    # Atomic write: write to temp file, then rename
    temp_file = STATE_FILE + ".tmp"
    with open(temp_file, 'w') as f:
        json.dump(data, f, indent=2)

    Path(temp_file).replace(STATE_FILE)
    print(f"State updated: last_execution_date = {execution_date.strftime('%Y-%m-%d')}")


def acquire_lock():
    """Acquire execution lock to prevent concurrent runs.

    Returns:
        file object if lock acquired, None otherwise
    """
    ensure_state_directory()

    try:
        lock_file = open(LOCK_FILE, 'w')
        fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        lock_file.write(f"{datetime.now().isoformat()}\n")
        lock_file.flush()
        return lock_file
    except (IOError, OSError):
        return None


def release_lock(lock_file):
    """Release execution lock.

    Args:
        lock_file: file object returned by acquire_lock()
    """
    if lock_file:
        try:
            fcntl.flock(lock_file, fcntl.LOCK_UN)
            lock_file.close()
            Path(LOCK_FILE).unlink(missing_ok=True)
        except Exception as e:
            print(f"Warning: Could not release lock: {e}")


def get_missed_dates():
    """Get list of dates that need to be processed.

    Returns:
        List of datetime.date objects in chronological order
    """
    last_date = get_last_execution_date()
    today = datetime.now().date()

    # First run - only process today
    if last_date is None:
        print("First run detected - will process today only")
        return [today]

    # Already processed today
    if last_date >= today:
        print(f"Already up to date (last execution: {last_date.strftime('%Y-%m-%d')})")
        return []

    # Calculate missed dates
    missed = []
    current = last_date + timedelta(days=1)

    while current <= today:
        missed.append(current)
        current += timedelta(days=1)

    if len(missed) > 1:
        print(f"Detected {len(missed)} missed days: {missed[0].strftime('%Y-%m-%d')} to {missed[-1].strftime('%Y-%m-%d')}")
    else:
        print(f"Processing today: {missed[0].strftime('%Y-%m-%d')}")

    return missed
