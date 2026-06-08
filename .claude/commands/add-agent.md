# Add New CRM Agent

You are scaffolding a new AI agent for this social media CRM.
Existing agents (use as templates): `content_agent/agent.py`, `content_agent/research_agent.py`.
All source files live in `content_agent/`. Language: Hebrew.

## Usage

If `$ARGUMENTS` is provided, treat it as the description of the new agent's purpose.
Otherwise, ask: "What should the new agent do? Describe its purpose and what it outputs."

## Steps

### Step 1 — Read the pattern
Read `content_agent/agent.py` and `content_agent/research_agent.py` to understand:
- Class structure: `__init__(self, api_key: str, brand_voice: BrandVoice)`
- Model constant at module level: `MODEL = "claude-sonnet-4-6"`
- Anthropic client usage: `self.client = anthropic.Anthropic(api_key=api_key)`
- System prompt as ALL_CAPS_CONSTANT at module level
- Main method returns a typed dataclass report

### Step 2 — Create the agent file
Create `content_agent/<name>_agent.py` following the exact same pattern:
- Import `anthropic`, `BrandVoice` from `brand_voice`, dataclass from `<name>_report`
- `MODEL = "claude-sonnet-4-6"` constant
- Class with `__init__` and one main public method
- System prompt in Hebrew, platform-aware if relevant
- Return a structured dataclass (not raw string)

### Step 3 — Create the report dataclass file
Create `content_agent/<name>_report.py` with:
- `@dataclass` class(es) representing the agent's output
- Type hints on every field
- A `to_dict()` method for DB serialization

### Step 4 — Create the CLI file
Create `content_agent/<name>_cli.py` with:
- Argparse or interactive menu matching the style of `research_cli.py`
- Loads `ANTHROPIC_API_KEY` from `.env` via `python-dotenv`
- Prints output in Hebrew-friendly format
- Works standalone: `python <name>_cli.py`

### Step 5 — Add to GUI
In `content_agent/gui.py`:
- Add import at the top
- Add a button entry in the sidebar `actions` list: `("<AgentName>", self.open_<name>_menu)`
- Add method `open_<name>_menu(self)` following the pattern of `open_research_menu`

### Step 6 — Add to CRM hub
In `content_agent/crm.py`:
- Import the new CLI module
- Add a menu item in the main dashboard

### Step 7 — Write a basic test
Create `content_agent/tests/test_<name>_agent.py`:
- Mock `anthropic.Anthropic` with `unittest.mock.patch`
- Test the main method returns the correct dataclass type
- Test error handling when API call fails

## Rules
- Follow the exact import and class pattern of existing agents — no deviations
- System prompts must be ALL_CAPS_CONSTANTS at module level
- The CLI must be runnable standalone
- Never use `print()` for errors; raise exceptions with clear messages
- All output text facing the user must be in Hebrew
