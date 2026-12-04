import ollama
from datetime import datetime
from pathlib import Path
import subprocess
import sys
import shlex

SANDBOX = Path.home() / "ollama-agents" / "jarvis_agent" / "jarvis_files"
SANDBOX.mkdir(exist_ok=True)

CANCELLED_MSG = "The action was cancelled by the user."
SKIPPED_MSG = "This action was skipped because an earlier action was cancelled by the user."

CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BOLD = "\033[1m"
RESET = "\033[0m"
GREEN_P = "\001\033[92m\002"
RESET_P = "\001\033[0m\002"

def safe_path(name: str) -> Path:
    p = (SANDBOX / name).resolve()
    if not p.is_relative_to(SANDBOX.resolve()):
        raise ValueError("Path is outside the allowed folder")
    return p

def get_time() -> str:
    """Get the current date and time."""
    return datetime.now().strftime("%A, %B %d, %Y, %I:%M %p")

def list_tools() -> str:
    """List the tools available."""
    return "\n".join(TOOLS)

def list_files() -> str:
    """List the files in the assistant's folder."""
    names = [p.name for p in SANDBOX.iterdir()]
    return "\n".join(names) or "(folder is empty)"

def read_file(filename: str) -> str:
    """Read a text file from the assistant's folder.

    Args:
        filename: Name of the file to read
    """
    try:
        return safe_path(filename).read_text()
    except Exception as e:
        return f"Error: {e}"
    
def write_file(filename: str, to_write: str) -> str:
    """Write text to file in the assistant's folder.

    Args:
        filename: Name of the file to write
        to_write: The text that will be written to the file
    """
    if(confirm(f"write {filename}")):
        try:
            return safe_path(filename).write_text(to_write)
        except Exception as e:
            return f"Error: {e}"
    else:
        return CANCELLED_MSG
    
def run_python(filename: str, args: str) -> str:
    """Run a python script in the assistant's folder.

    Args:
        filename: Name of the python file to run
        args: Optional command-line arguments, separated by spaces (for example "3 4 5")
    """
    
    path = safe_path(filename)
    lines = path.read_text().splitlines()
    print(f"  File to be executed: {filename}")
    print("\n".join(f"    {line[:100]}" for line in lines[:20]))
    if len(lines) > 20:
        print(f"    ... {len(lines) - 20} more lines not shown")
    
    if(confirm(f"run {filename}")):
        
        try:
            cmd = [sys.executable, str(path), *shlex.split(args)]
            result = subprocess.run(cmd, 
                                    capture_output=True, 
                                    text=True,
                                    timeout=10, 
                                    cwd=SANDBOX)
            
            output = result.stdout
            if result.returncode != 0:
                output += (
                    f"\nThe script failed with exit code {result.returncode}."
                    f"\nError output:\n{result.stderr}"
                )
            if output == "":
                return "The script ran with no output."
            else:
                return output
        except subprocess.TimeoutExpired:
            return "The command timed out."
    else:
        return CANCELLED_MSG

TOOLS = {f.__name__: f for f in [get_time, list_tools, list_files, read_file, write_file, run_python]}

def confirm(message: str) -> bool:
    """Asks the user to confirm an action. Not a tool.
    
    Args:
        message: Action to confirm
    """
    while True:
        print(f"{YELLOW}{BOLD}JARVIS:{RESET} Sir, are you sure you want to {message}?")
        try:
            response = input("  (y/n): ").lower().strip()
        except Exception as e:
            print("  No input received, cancelling")
            return False
        
        if response in('y', 'yes'):
            return True
        elif response in ('n', 'no'):
            return False
        else:
            print("Please enter 'y' or 'n'.")

messages = []
while True:
    user = input(f"{GREEN_P}{BOLD}YOU:{RESET_P} ")
    if user.strip().lower() in ("exit", "quit"):
        break
    if user.strip().lower() == "/clear":
        messages.clear()
    
    messages.append({"role": "user", "content": user})
    
    declined = False

    while True:
        response = ollama.chat(
        model="jarvis", messages=messages,
        tools=list(TOOLS.values()), think=False,
        )
        messages.append(response.message)

        if not response.message.tool_calls:
            print(f"{YELLOW}{BOLD}JARVIS:{RESET}", response.message.content)
            break

        declined = False
        for call in response.message.tool_calls:
            name = call.function.name

            if declined:
                messages.append(
                    {"role": "tool", "tool_name": name, "content": SKIPPED_MSG}
                )
                continue

            print(f"  {CYAN}[using tool: {name}]{RESET}")
            try:
                result = str(TOOLS[name](**call.function.arguments))
            except Exception as e:
                result = f"Error: {e}"

            messages.append({"role": "tool", "tool_name": name, "content": result})

            if result == CANCELLED_MSG:
                declined = True

        if declined:
            print(f"{YELLOW}{BOLD}JARVIS:{RESET} Understood, sir.")
            messages.append({"role": "assistant", "content": "Understood, sir."})
            break