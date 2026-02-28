import json
import yaml
from typing import Any
from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
Result=os.path.join(BASE_DIR, "Result")
os.makedirs(Result, exist_ok=True)
# ===============================
# Stage Prompts
# ===============================

STAGE_A_PROMPT = """
# Prompt: Generate Agent JSON

You are tasked with creating the agent JSON for a voice-based Meta CX Agent.  
The agent must include:

- `agentName`: AppointmentBookingBot  
- `description`: Voice bot that manages appointments (book, cancel, reschedule, view)  
- `persona`: Define tone, energy, verbosity  
- `voice`: Define voice attributes (type, gender, pitch, speed)  
- `welcomeMessage`: Greeting message for users  
- `intents`:  
  - **BookAppointment** → Collect name and date, check availability via API, confirm or reject  
  - **ViewAppointments** → Call API to list appointments, display results  
- `fallbackIntent`: Polite error message when input is not understood  
- `escalationLogic`: Trigger phrases (agent, human, representative) and escalation state  

## include only that intent that are needed in given request,you have to add intents based on given request.
## Output Format
Generate JSON  in valid JSON format.  
Do not include backend function definitions here — those will be in `functions.yaml`.  

"""

# - ** CancelAppointment ** → Ask
# for appointment name, call API to delete, confirm cancellation
# - ** RescheduleAppointment ** → Ask
# for appointment name and new date, call API to reschedule, confirm

STAGE_B_PROMPT = """
# Prompt: Generate Functions JSON

You are tasked with creating the function JSON for a voice-based Meta CX Agent.  
This file must define backend functions separately from the agent configuration.

Include the functions that are required for intents in agent configuration ,for example:
- **CheckAvailability** → Verify slot availability  
- **DeleteAppointment** → Cancel an appointment  



Each function should include:
- `name`
- `description`
- `parameters` (inputs)
- `outputs` (expected return values)

## Output Format
Generate **only the functions JSON in valid JSON format.  
Do not include agent persona, intents, or escalation logic here — those belong in `agent.yaml`.  

"""
#
# - **RescheduleAppointment** → Reschedule an appointment
# - **ListAppointments** → Retrieve all current appointments

# ===============================
# Stage C: LLM-based Assembler
# ===============================

STAGE_C_PROMPT_LLM = """
You are a deployment assembler for a Meta CX Agent.

Task:
1. Take the agent JSON and function JSON.
2. For each intent, determine the best matching function.
3. Map intent slots to function parameters where possible.
4. Produce a deployment-ready assemble JSON.

Output format:
{
  "agent": {...},
  "functions": [...],
  "intentFunctionMapping": {
    "IntentName": {
      "function": "FunctionName",
      "slotParameterMapping": {"slotName": "parameterName"}
    }
  },
  "validation": {
    "errors": [],
    "warnings": []
  }
}

Rules:
- Use exact or partial name matches for intent → function mapping.
- Map slots to parameters if they exist in function "parameters.properties".
- Include errors or warnings for unmatched intents/slots.
- Return valid JSON only.
"""

# ===============================
# Initialize Groq Client
# ===============================

client = Groq()

# ===============================
# LLM CALL
# ===============================

def call_llm(system_prompt, user_prompt):
    try:
        response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.2,
            response_format={"type": "json_object"}
        )
        return response.choices[0].message.content
    except Exception as e:
        print("Error:", e)
        return None

# ===============================
# JSON SAFE PARSER
# ===============================

def safe_json_parse(json_string: str, retries: int = 2,
                    system_prompt: str = "", user_prompt_hint: str = "") -> Any:
    for attempt in range(retries + 1):
        try:
            return json.loads(json_string)
        except json.JSONDecodeError:
            if attempt == retries:
                raise ValueError(f"Invalid JSON after {retries} retries.")
            repair_prompt = f"""
Fix the following invalid JSON and return valid JSON only:
{json_string}
"""
            json_string = call_llm(system_prompt, repair_prompt)

# ===============================
# Stage Functions
# ===============================

def stage_a_create_agent(user_request: str):
    raw_agent = call_llm(STAGE_A_PROMPT, user_request)
    return safe_json_parse(raw_agent, system_prompt=STAGE_A_PROMPT)

def stage_b_create_functions(agent_json: dict):
    raw_functions = call_llm(STAGE_B_PROMPT, json.dumps(agent_json))
    return safe_json_parse(raw_functions, system_prompt=STAGE_B_PROMPT)


def stage_c_assemble(agent_json: dict, functions_json: dict):
    """
    LLM-based Stage C: assemble agent + functions into deployable structure.
    Uses Groq LLM to automatically map intents → functions and slots → parameters.
    """

    # Ensure functions_json is a list
    if isinstance(functions_json, dict) and "functions" in functions_json:
        functions_json_list = functions_json["functions"]
    elif isinstance(functions_json, list):
        functions_json_list = functions_json
    else:
        raise ValueError("functions_json must be a list or dict with 'functions' key.")

    # Prepare input for LLM
    user_prompt = f"""
Agent JSON:
{json.dumps(agent_json, indent=2)}

Functions JSON:
{json.dumps(functions_json_list, indent=2)}
"""

    # Call LLM
    raw_response = call_llm(STAGE_C_PROMPT_LLM, user_prompt)
    assemble_json = safe_json_parse(raw_response, system_prompt=STAGE_C_PROMPT_LLM)

    return assemble_json
def export_yaml_files(agent_json, functions_json, assemble_json):

    # Agent YAML
    with open(os.path.join(Result, "agent.yaml"), "w") as f:
        yaml.dump(agent_json, f, sort_keys=False)

    # Functions YAML
    with open(os.path.join(Result, "functions.yaml"), "w") as f:
        yaml.dump({"functions": functions_json}, f, sort_keys=False)

    # Assemble YAML (Replaces deployment.yaml)
    with open(os.path.join(Result, "assemble.yaml"), "w") as f:
        yaml.dump({"assemble": assemble_json}, f, sort_keys=False)

    # Orchestration Metadata
    orchestration_data = {
        "version": "1.0",
        "total_intents": len(agent_json.get("intents", [])),
        "total_functions": len(functions_json)
    }

    with open(os.path.join(Result, "orchestration.yaml"), "w") as f:
        yaml.dump(orchestration_data, f, sort_keys=False)

    print("✅ Generated Files:")
    print(" - agent.yaml")
    print(" - functions.yaml")
    print(" - assemble.yaml")
    print(" - orchestration.yaml")

    # ===============================
    # YAML EXPORTER
    # ===============================

    def export_yaml_files(agent_json, functions_json, assemble_json):
        # Agent YAML
        with open(os.path.join(Result, "agent.yaml"), "w") as f:
            yaml.dump(agent_json, f, sort_keys=False)

        # Functions YAML
        with open(os.path.join(Result, "functions.yaml"), "w") as f:
            yaml.dump({"functions": functions_json}, f, sort_keys=False)

        # Assemble YAML (Replaces deployment.yaml)
        with open(os.path.join(Result, "assemble.yaml"), "w") as f:
            yaml.dump({"assemble": assemble_json}, f, sort_keys=False)

        # Orchestration Metadata
        orchestration_data = {
            "version": "1.0",
            "total_intents": len(agent_json.get("intents", [])),
            "total_functions": len(functions_json)
        }

        with open(os.path.join(Result, "orchestration.yaml"), "w") as f:
            yaml.dump(orchestration_data, f, sort_keys=False)

        print("✅ Generated Files:")
        print(" - agent.yaml")
        print(" - functions.yaml")
        print(" - assemble.yaml")
        print(" - orchestration.yaml")

# ===============================
# Meta Agent Orchestrator
# ===============================

def meta_agent(user_request: str):
    agent_json = stage_a_create_agent(user_request)
    functions_json = stage_b_create_functions(agent_json)
    assemble_json = stage_c_assemble(agent_json, functions_json)

    export_yaml_files(agent_json, functions_json, assemble_json)
# ===============================
# Example Usage
# ===============================

if __name__ == "__main__":
    user_request = '''Create a support bot for
                                - **appointment booking** ->It should greet, ask for name and date, and confirm availability via an API.,.
                                - ** CancelAppointment ** → Ask for appointment name, call API to delete, confirm cancellation.
                                - ** RescheduleAppointment ** → Ask for appointment name and new date, call API to reschedule, confirm
                                '''
   result = meta_agent(user_request)
