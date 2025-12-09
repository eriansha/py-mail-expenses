# Issue: Automated Scheduling with Retry and Catch-up Mechanisms

## Overview

Implement automated execution of `main.py` to fetch and process bank transaction emails at regular intervals, with robust handling for missed executions, scheduler failures, and system downtime.

## Problem Statement

The current implementation of `gmail_client.py` uses `datetime.now().date()` to fetch only "today's" emails. If the scheduler:
- Fails to execute on a given day
- Is terminated or stopped
- Experiences system downtime or reboot

Then transaction emails from missed days will never be processed, resulting in gaps in the expense tracking data.

## Current Implementation Gap

**File**: `gmail_client.py` (lines 39-52)

```python
def build_today_query():
    """Build Gmail search query for today's date + payment phrases."""
    today = datetime.now().date()  # <-- Hardcoded to today
    tomorrow = today + timedelta(days=1)

    today_str = today.strftime("%Y/%m/%d")
    tomorrow_str = tomorrow.strftime("%Y/%m/%d")

    query = (
        f'"Kamu telah melakukan transfer" OR "Kamu telah membayar" '
        f'after:{today_str} before:{tomorrow_str}'
    )
    return query
```

**Issue**: No parameter to specify which date to process - always uses current date.

## Requirements (EARS Notation)

### Functional Requirements

**FR-1: Scheduled Execution**
- WHEN the configured schedule time arrives, THEN the system SHALL execute `main.py` automatically
- The system SHALL support configurable execution intervals (e.g., daily at specific time)

**FR-2: Last Execution Tracking**
- WHEN the script executes successfully, THEN the system SHALL record the execution date in a state file
- The state file SHALL persist the last successfully processed date

**FR-3: Missed Execution Detection**
- WHEN the script starts, THEN it SHALL compare current date with last execution date
- IF one or more days were missed, THEN the system SHALL detect and process all missed days

**FR-4: Date Range Processing**
- WHEN processing missed executions, THEN the system SHALL fetch emails for each missed day
- The system SHALL process days sequentially from oldest to newest
- The system SHALL update the last execution date after each successful day

**FR-5: Retry on Failure**
- IF an execution fails, THEN the system SHALL retry up to N times with exponential backoff
- IF all retries fail, THEN the system SHALL log the error and NOT update the last execution date
- The next scheduled run SHALL attempt to process the failed date again

**FR-6: Execution Lock**
- WHEN starting execution, THEN the system SHALL create a lock file
- IF a lock file exists, THEN the system SHALL skip execution (previous run still in progress)
- WHEN execution completes, THEN the system SHALL remove the lock file

**FR-7: Execution Logging**
- WHEN the automated execution runs, THEN the system SHALL log execution details to a log file
- Log entries SHALL include: timestamp, date range processed, success/failure status, error messages

### Non-Functional Requirements

**NFR-1: Data Completeness**
- The system SHALL ensure no transaction emails are missed due to scheduler downtime
- The catch-up mechanism SHALL be automatic and require no manual intervention

**NFR-2: Reliability**
- The scheduling mechanism SHALL survive system restarts
- The state file SHALL be resilient to corruption (use atomic writes)

**NFR-3: Idempotency**
- Processing the same date multiple times SHALL NOT create duplicate entries in Google Sheets
- The system SHOULD detect and skip already-processed transactions (future enhancement)

## Proposed Solutions

### Solution Components

#### Component 1: Date Parameterization

**Modify `gmail_client.py`** to accept target date parameter:

```python
def build_date_query(target_date=None):
    """Build Gmail search query for specific date + payment phrases.

    Args:
        target_date: datetime.date object. If None, uses today.

    Returns:
        Gmail search query string
    """
    if target_date is None:
        target_date = datetime.now().date()

    next_day = target_date + timedelta(days=1)

    date_str = target_date.strftime("%Y/%m/%d")
    next_day_str = next_day.strftime("%Y/%m/%d")

    query = (
        f'"Kamu telah melakukan transfer" OR "Kamu telah membayar" '
        f'after:{date_str} before:{next_day_str}'
    )

    return query


def fetch_messages_for_date(service, target_date=None):
    """Fetch all messages matching payment query for specific date.

    Args:
        service: Gmail API service
        target_date: datetime.date object. If None, uses today.

    Returns:
        List of message objects
    """
    query = build_date_query(target_date)
    date_display = target_date.strftime("%Y-%m-%d") if target_date else "today"
    print(f"Fetching messages for {date_display}: {query}")

    result = service.users().messages().list(
        userId="me",
        q=query
    ).execute()

    messages = result.get("messages", [])
    return messages
```

**Changes**:
- Rename `build_today_query()` ’ `build_date_query(target_date=None)`
- Rename `fetch_todays_messages()` ’ `fetch_messages_for_date(service, target_date=None)`
- Maintain backward compatibility (None = today)

#### Component 2: State Management

**Create `state_manager.py`** for tracking execution state:

**Key Functions**:
- `get_last_execution_date()` - Read last processed date from state file
- `update_last_execution_date(date)` - Atomic write to update state
- `get_missed_dates()` - Calculate dates between last execution and today
- `acquire_lock()` - Create lock file to prevent concurrent execution
- `release_lock()` - Remove lock file

**State File**: `state/last_execution.json`
```json
{
  "last_execution_date": "2024-12-08",
  "updated_at": "2024-12-08T18:05:32"
}
```

**Lock File**: `state/execution.lock`
- Uses `fcntl` for Unix file locking
- Prevents concurrent script executions

#### Component 3: Enhanced Main Script

**Modify `main.py`** to add catch-up logic:

**New Function**: `main_with_catchup()`
1. Acquire execution lock (exit if locked)
2. Get list of missed dates from state manager
3. For each date (oldest to newest):
   - Process date with retry logic
   - On success: update state file
   - On failure: log error, don't update state (will retry next run)
4. Release lock

**Retry Logic**:
- Max retries: 3
- Exponential backoff: 5s, 10s, 20s
- Only update state on success

**Example Flow**:
```
Last execution: 2024-12-05
Current date: 2024-12-09
System was down for 3 days

On next execution:
1. Detect missed dates: [2024-12-06, 2024-12-07, 2024-12-08, 2024-12-09]
2. Process 2024-12-06 ’ Success ’ Update state
3. Process 2024-12-07 ’ Success ’ Update state
4. Process 2024-12-08 ’ Failure ’ Retry ’ Success ’ Update state
5. Process 2024-12-09 ’ Success ’ Update state
```

## Scheduling Options

### Option 1: Cron (Linux/macOS) P Recommended for Unix

**Pros**:
- Native to Unix systems, no additional software
- Very reliable, survives reboots
- Minimal resource usage
- Standard solution

**Cons**:
- Not available on Windows
- Basic cron syntax required
- Manual log configuration

**Setup Complexity**: Low

**Example**:
```bash
# Edit crontab
crontab -e

# Run daily at 6 PM (18:00)
0 18 * * * cd /Users/ivan/Developer/py-mail-expenses && /usr/bin/python3 main.py >> logs/cron.log 2>&1

# Run every 6 hours
0 */6 * * * cd /Users/ivan/Developer/py-mail-expenses && /usr/bin/python3 main.py >> logs/cron.log 2>&1

# Run at 9 AM, 1 PM, and 6 PM
0 9,13,18 * * * cd /Users/ivan/Developer/py-mail-expenses && /usr/bin/python3 main.py >> logs/cron.log 2>&1
```

**With Catch-up**: If system is down for 3 days, next cron execution automatically processes all 3 missed days.

---

### Option 2: Launchd (macOS) P Best for macOS

**Pros**:
- Native to macOS, more robust than cron
- Survives reboots automatically
- Better error handling and logging
- Recommended by Apple over cron

**Cons**:
- macOS-only
- XML configuration (verbose)
- Steeper learning curve

**Setup Complexity**: Medium

**Example**: `~/Library/LaunchAgents/com.user.expense-tracker.plist`

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
    "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.user.expense-tracker</string>

    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>main.py</string>
    </array>

    <key>WorkingDirectory</key>
    <string>/Users/ivan/Developer/py-mail-expenses</string>

    <!-- Run daily at 6 PM -->
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>18</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>

    <!-- Logging -->
    <key>StandardOutPath</key>
    <string>/Users/ivan/Developer/py-mail-expenses/logs/launchd.log</string>

    <key>StandardErrorPath</key>
    <string>/Users/ivan/Developer/py-mail-expenses/logs/launchd-error.log</string>

    <!-- Don't run on load -->
    <key>RunAtLoad</key>
    <false/>
</dict>
</plist>
```

**Load and start**:
```bash
# Load the agent
launchctl load ~/Library/LaunchAgents/com.user.expense-tracker.plist

# Test run immediately
launchctl start com.user.expense-tracker

# Check status
launchctl list | grep expense-tracker

# View logs
tail -f ~/Developer/py-mail-expenses/logs/launchd.log
```

---

### Option 3: Systemd Timer (Linux) P Best for Linux

**Pros**:
- Modern Linux solution
- Better logging integration (journalctl)
- Flexible timing options
- Can define dependencies
- Automatic restart on failure

**Cons**:
- Linux-only
- More complex setup
- Requires systemd

**Setup Complexity**: Medium

**Service File**: `/etc/systemd/system/expense-tracker.service`

```ini
[Unit]
Description=Expense Tracker - Process Bank Emails
After=network-online.target

[Service]
Type=oneshot
User=ivan
WorkingDirectory=/Users/ivan/Developer/py-mail-expenses
ExecStart=/usr/bin/python3 main.py
StandardOutput=journal
StandardError=journal

# Restart on failure
Restart=on-failure
RestartSec=300
```

**Timer File**: `/etc/systemd/system/expense-tracker.timer`

```ini
[Unit]
Description=Run Expense Tracker Daily

[Timer]
# Run daily at 6 PM
OnCalendar=18:00
# Run even if system was off at scheduled time
Persistent=true

[Install]
WantedBy=timers.target
```

**Enable and start**:
```bash
# Enable timer to start on boot
sudo systemctl enable expense-tracker.timer

# Start timer now
sudo systemctl start expense-tracker.timer

# Check status
systemctl status expense-tracker.timer

# View logs
journalctl -u expense-tracker.service -f
```

---

### Option 4: Python APScheduler (Cross-platform)

**Pros**:
- Cross-platform (Windows, macOS, Linux)
- Python-native solution
- Flexible scheduling
- Programmatic control

**Cons**:
- Requires additional package
- Must run continuously in background
- Doesn't auto-restart after reboot (needs service setup)

**Setup Complexity**: Medium

**Example**: `scheduler.py`

```python
"""Background scheduler for expense tracker."""
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
import subprocess
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/scheduler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def run_expense_tracker():
    """Execute main.py as subprocess."""
    logger.info("Starting expense tracker execution")
    try:
        result = subprocess.run(
            ["python3", "main.py"],
            capture_output=True,
            text=True,
            cwd="/Users/ivan/Developer/py-mail-expenses"
        )

        logger.info(f"Execution completed with exit code: {result.returncode}")

        if result.stdout:
            logger.info(f"Output: {result.stdout}")

        if result.returncode != 0 and result.stderr:
            logger.error(f"Errors: {result.stderr}")

    except Exception as e:
        logger.error(f"Execution failed: {e}")

scheduler = BlockingScheduler()

# Run daily at 6 PM
scheduler.add_job(
    run_expense_tracker,
    CronTrigger(hour=18, minute=0),
    id='daily_expense_tracker',
    replace_existing=True
)

logger.info("Scheduler started. Press Ctrl+C to exit.")
scheduler.start()
```

**Run in background**:
```bash
# Using nohup
nohup python3 scheduler.py &

# Or with screen
screen -S expense-tracker
python3 scheduler.py
# Ctrl+A, D to detach
```

---

### Option 5: Task Scheduler (Windows)

**Pros**:
- Native Windows solution
- GUI-based configuration
- Survives reboots

**Cons**:
- Windows-only
- Less flexible than Unix options

**Setup Complexity**: Low (GUI) / Medium (PowerShell)

**PowerShell Script**:
```powershell
$action = New-ScheduledTaskAction `
    -Execute "python.exe" `
    -Argument "main.py" `
    -WorkingDirectory "C:\Users\ivan\Developer\py-mail-expenses"

$trigger = New-ScheduledTaskTrigger -Daily -At 6pm

Register-ScheduledTask `
    -Action $action `
    -Trigger $trigger `
    -TaskName "ExpenseTracker" `
    -Description "Daily bank email processing"
```

---

## Comparison Matrix

| Option | macOS | Linux | Windows | Complexity | Auto-Restart | Best For |
|--------|-------|-------|---------|------------|--------------|----------|
| **Cron** |  |  | L | Low |  | Quick Unix setup |
| **Launchd** |  | L | L | Medium |  | macOS production |
| **Systemd** | L |  | L | Medium |  | Linux servers |
| **APScheduler** |  |  |  | Medium | L* | Cross-platform dev |
| **Task Scheduler** | L | L |  | Low |  | Windows users |

*Needs additional service wrapper for auto-restart

## Recommended Approach

**For macOS (current environment)**: Launchd
- Native, robust, survives reboots
- Better than cron for production use

**For Linux**: Systemd Timer
- Modern, feature-rich
- Best logging and monitoring

**For Windows**: Task Scheduler
- Native, simple setup

**For Development/Testing**: Cron (Unix) or Manual runs
- Simplest to set up and modify

## Implementation Plan

### Phase 1: Date Parameterization (2-3 hours)

**Files to modify**:
- `gmail_client.py` - Add date parameter to query functions

**Tasks**:
1. Rename `build_today_query()` ’ `build_date_query(target_date=None)`
2. Rename `fetch_todays_messages()` ’ `fetch_messages_for_date(service, target_date=None)`
3. Add date parameter handling with None default
4. Update function calls in `main.py`
5. Test with specific dates

### Phase 2: State Management (3-4 hours)

**Files to create**:
- `state_manager.py` - State tracking and locking

**Tasks**:
1. Create `state/` directory
2. Implement `get_last_execution_date()`
3. Implement `update_last_execution_date()`
4. Implement `get_missed_dates()`
5. Implement `acquire_lock()` and `release_lock()` with fcntl
6. Add to `.gitignore`: `state/*.json`, `state/*.lock`
7. Test state persistence and lock mechanism

### Phase 3: Enhanced Main Script (4-5 hours)

**Files to modify**:
- `main.py` - Add catch-up and retry logic

**Tasks**:
1. Import state manager functions
2. Create `process_date(service, claude, sheets, target_date)` function
3. Implement `main_with_catchup()`:
   - Acquire lock
   - Get missed dates
   - Process each date with retry
   - Update state on success
   - Release lock
4. Add retry logic with exponential backoff
5. Improve logging output
6. Handle all edge cases

### Phase 4: Scheduler Setup (1-2 hours)

**Tasks**:
1. Create `logs/` directory
2. Choose scheduler (Launchd for macOS)
3. Create configuration file
4. Test manual execution
5. Load/enable scheduler
6. Monitor first execution

### Phase 5: Testing & Validation (2-3 hours)

**Test scenarios**:
1. Normal daily execution
2. Missed single day (stop for 1 day)
3. Missed multiple days (stop for 5 days)
4. Failure recovery (simulate API failure)
5. Concurrent execution prevention
6. System reboot recovery

## Testing Scenarios

### Test 1: Normal Execution
```bash
# Ensure state is clean
rm -f state/last_execution.json

# Run manually
python3 main.py

# Check state file created
cat state/last_execution.json
```

**Expected**: Processes today, creates state file

### Test 2: Missed Single Day
```bash
# Manually set last execution to yesterday
echo '{"last_execution_date": "2024-12-08"}' > state/last_execution.json

# Run script (current date: 2024-12-09)
python3 main.py
```

**Expected**: Processes 2024-12-09, updates state

### Test 3: Missed Multiple Days
```bash
# Set last execution to 5 days ago
echo '{"last_execution_date": "2024-12-04"}' > state/last_execution.json

# Run script (current date: 2024-12-09)
python3 main.py
```

**Expected**: Processes 2024-12-05, 06, 07, 08, 09 sequentially

### Test 4: Concurrent Execution Prevention
```bash
# Terminal 1: Start long-running execution
python3 main.py

# Terminal 2: Try to run concurrently
python3 main.py
```

**Expected**: Second run exits with "Already running" message

### Test 5: Failure Recovery
```bash
# Disconnect internet, run script
python3 main.py

# Reconnect, run again
python3 main.py
```

**Expected**: First run fails and retries, state not updated. Second run processes failed date successfully.

## Execution Frequency Recommendations

**Conservative** (Recommended):
- **Once daily** at end of day (6-8 PM)
- Catches all transactions from the day
- Low API usage

**Moderate**:
- **2-3 times daily** (morning, afternoon, evening)
- More timely processing
- Acceptable API usage

**Aggressive**:
- **Every 4-6 hours**
- Very timely, but may hit API limits
- Not recommended unless needed

**Not Recommended**:
- More frequent than hourly
- Risk of API rate limits
- Unnecessary load on services

## Files to Create/Modify

### Create
- `state_manager.py` - State and lock management
- `state/.gitignore` - Exclude state files from git
- `logs/.gitignore` - Exclude log files from git
- Scheduler config file (launchd plist, systemd units, etc.)

### Modify
- `gmail_client.py` - Add date parameter
- `main.py` - Add catch-up logic
- `.gitignore` - Add `state/` and `logs/` directories
- `requirements.txt` - Add `apscheduler` if using Python scheduler
- `README.md` - Document scheduling setup

### Update Documentation
- Add "Automated Scheduling" section to README
- Document catch-up mechanism
- Document state management
- Add troubleshooting for scheduler

## Success Criteria

-  Script accepts date parameter for processing specific dates
-  State file tracks last successful execution date
-  Missed dates automatically detected and processed
-  Retry logic handles transient failures
-  Lock file prevents concurrent executions
-  Scheduler survives system reboots
-  No duplicate transactions in Google Sheets
-  Clear logs for monitoring and troubleshooting
-  Catch-up tested with 5+ day gap

## Future Enhancements

**Phase 2 Features**:
- Notification system (email/Slack) on failures
- Web dashboard for monitoring execution history
- Configurable retry attempts and delays via .env
- Duplicate transaction detection in Sheets (checksum-based)
- Dry-run mode for testing without writing to Sheets
- Maximum catch-up window (e.g., only process last 30 days)
- Parallel date processing (with rate limiting)

## Security Considerations

- Lock file should have appropriate permissions (600)
- State file should not contain sensitive data
- Logs should not log API keys or credentials
- Scheduler should run with user permissions (not root)
- Ensure `.env` file is loaded correctly in scheduled execution

## Monitoring

**Key Metrics**:
- Last successful execution date
- Number of missed days caught up
- Retry count per execution
- Execution duration
- API errors/failures

**Log Monitoring**:
```bash
# Watch logs in real-time
tail -f logs/cron.log

# Search for failures
grep -i "error\|fail" logs/cron.log

# Check execution history
grep "Successfully processed" logs/cron.log
```

## Related Documentation

- Gmail API Search Documentation: https://support.google.com/mail/answer/7190
- Cron Syntax: https://crontab.guru/
- Launchd Documentation: https://www.launchd.info/
- Systemd Timers: https://www.freedesktop.org/software/systemd/man/systemd.timer.html
