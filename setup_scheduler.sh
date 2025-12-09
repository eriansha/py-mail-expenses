#!/bin/bash
#
# Setup Script for Launchd Scheduler
# Installs and manages the expense tracker launchd agent
#

set -e

PROJECT_DIR="/Users/ivan/Developer/py-mail-expenses"
PLIST_FILE="$PROJECT_DIR/com.user.expense-tracker.plist"
LAUNCHD_DIR="$HOME/Library/LaunchAgents"
INSTALLED_PLIST="$LAUNCHD_DIR/com.user.expense-tracker.plist"
LABEL="com.user.expense-tracker"

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_header() {
    echo -e "\n${BLUE}$1${NC}"
    echo -e "${BLUE}$(echo $1 | sed 's/./=/g')${NC}\n"
}

# Check if agent is loaded
is_loaded() {
    launchctl list | grep -q "$LABEL"
}

# Install the agent
install_agent() {
    print_header "Installing Expense Tracker Scheduler"

    # Ensure LaunchAgents directory exists
    mkdir -p "$LAUNCHD_DIR"

    # Copy plist file
    if [ ! -f "$PLIST_FILE" ]; then
        print_error "Plist file not found: $PLIST_FILE"
        exit 1
    fi

    cp "$PLIST_FILE" "$INSTALLED_PLIST"
    print_success "Copied plist to: $INSTALLED_PLIST"

    # Load the agent
    launchctl load "$INSTALLED_PLIST"
    print_success "Agent loaded"

    # Verify
    if is_loaded; then
        print_success "Agent is running"
    else
        print_error "Agent failed to load"
        exit 1
    fi

    print_info "The expense tracker will run daily at 6 PM (18:00)"
}

# Uninstall the agent
uninstall_agent() {
    print_header "Uninstalling Expense Tracker Scheduler"

    if is_loaded; then
        launchctl unload "$INSTALLED_PLIST"
        print_success "Agent unloaded"
    else
        print_info "Agent is not loaded"
    fi

    if [ -f "$INSTALLED_PLIST" ]; then
        rm "$INSTALLED_PLIST"
        print_success "Removed plist file"
    fi

    print_success "Uninstall complete"
}

# Check status
check_status() {
    print_header "Expense Tracker Status"

    if is_loaded; then
        print_success "Agent is loaded and running"

        # Show schedule
        echo ""
        print_info "Schedule: Daily at 6 PM (18:00)"

        # Show recent logs if available
        if [ -f "$PROJECT_DIR/logs/launchd.log" ]; then
            echo ""
            print_info "Recent log entries:"
            tail -10 "$PROJECT_DIR/logs/launchd.log"
        fi
    else
        print_warning "Agent is not loaded"
        print_info "Run: $0 install"
    fi

    # Show state
    if [ -f "$PROJECT_DIR/state/last_execution.json" ]; then
        echo ""
        print_info "Last execution state:"
        cat "$PROJECT_DIR/state/last_execution.json"
    fi
}

# Start agent immediately (for testing)
start_now() {
    print_header "Starting Expense Tracker Now"

    if ! is_loaded; then
        print_error "Agent is not loaded. Run: $0 install"
        exit 1
    fi

    launchctl start "$LABEL"
    print_success "Started"
    print_info "Check logs at: $PROJECT_DIR/logs/launchd.log"
}

# Stop agent
stop_agent() {
    print_header "Stopping Expense Tracker"

    if ! is_loaded; then
        print_warning "Agent is not loaded"
        return
    fi

    launchctl stop "$LABEL"
    print_success "Stopped"
}

# Restart agent (reload configuration)
restart_agent() {
    print_header "Restarting Expense Tracker"

    if is_loaded; then
        launchctl unload "$INSTALLED_PLIST"
        print_info "Agent unloaded"
    fi

    cp "$PLIST_FILE" "$INSTALLED_PLIST"
    launchctl load "$INSTALLED_PLIST"

    if is_loaded; then
        print_success "Agent restarted with new configuration"
    else
        print_error "Failed to restart agent"
        exit 1
    fi
}

# View logs
view_logs() {
    print_header "Expense Tracker Logs"

    if [ -f "$PROJECT_DIR/logs/launchd.log" ]; then
        print_info "Standard Output:"
        echo "---"
        tail -50 "$PROJECT_DIR/logs/launchd.log"
    else
        print_warning "No standard output log found"
    fi

    echo ""

    if [ -f "$PROJECT_DIR/logs/launchd-error.log" ]; then
        print_info "Error Output:"
        echo "---"
        tail -50 "$PROJECT_DIR/logs/launchd-error.log"
    else
        print_info "No errors logged"
    fi
}

# Show help
show_help() {
    cat << EOF
Expense Tracker Scheduler Setup

Usage: $0 <command>

Commands:
    install     Install and start the launchd agent
    uninstall   Stop and remove the launchd agent
    status      Show current status and recent activity
    start       Start the agent immediately (for testing)
    stop        Stop the agent
    restart     Restart agent with updated configuration
    logs        View recent log output
    help        Show this help message

Examples:
    # Install and start scheduler
    $0 install

    # Check if it's running
    $0 status

    # Run immediately to test
    $0 start

    # View logs
    $0 logs

    # Uninstall
    $0 uninstall

Configuration:
    The scheduler runs daily at 6 PM (18:00)
    Edit $PLIST_FILE to change schedule
    After editing, run: $0 restart

Logs:
    Standard output: $PROJECT_DIR/logs/launchd.log
    Error output: $PROJECT_DIR/logs/launchd-error.log

State:
    Execution state: $PROJECT_DIR/state/last_execution.json
    Lock file: $PROJECT_DIR/state/execution.lock
EOF
}

# Main
case "${1:-help}" in
    install)
        install_agent
        ;;
    uninstall)
        uninstall_agent
        ;;
    status)
        check_status
        ;;
    start)
        start_now
        ;;
    stop)
        stop_agent
        ;;
    restart)
        restart_agent
        ;;
    logs)
        view_logs
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        print_error "Unknown command: $1"
        echo ""
        show_help
        exit 1
        ;;
esac
