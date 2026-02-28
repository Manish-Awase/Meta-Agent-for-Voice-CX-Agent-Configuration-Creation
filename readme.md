# Meta Agent for Voice CX Agent Creation

## Overview

This project implements a **Meta Agent** capable of generating and configuring **phone-based Customer Experience (CX) agents** using natural language. Non-technical users can describe a desired voice agent in plain English, and the system automatically produces JSON file:

1. **Structured conversation flow** (`Result/agent.yaml`)  
2. **Function definitions / backend API logic** (`Result/functions.yaml`)  
3. **Orchestration metadata** (`Result/orchestration.yaml`)  

The system separates responsibilities into three stages:

- **Stage A – Agent Creator:** Converts natural language requests into structured agent configuration.  
- **Stage B – Function Creator:** Identifies states requiring backend calls and generates function definitions with JSON Schema parameters.  
- **Stage C – Assembler / Validator:** Combines agent configuration and functions into deployment-ready orchestration metadata.

This setup allows for modular **Agent Creator**, **Function Creator**, and **Assembler** sub-agents.

---
## 🖼️ File Created
---

![Files Created](delivered.png)
---
## Architecture diagram for your Meta Agent pipeline
![Archtecture](archtecture.png)
## Features

- Converts plain English requests into structured agent configuration  
- Defines persona attributes (tone, energy, verbosity)  
- Generates conversation states with capture fields, fallback, and escalation logic  
- Marks states requiring backend API calls (`requires_function`)  
- Produces structured YAML files for integration into runtime engines  
- Modular workflow supports separate Agent Creator and Function Creator sub-agents  

---

## Deliverables

| Deliverable | File / Component           | Description |
|------------|----------------------------|------------|
| Meta Prompt / Prompt Chain | `main.py`                  | Stage A, B, C prompts for Agent Creator, Function Creator, and LLM-based Assembler |
| Agent Configuration | `agent.yaml`               | Conversation flow, persona, intents, slots, fallback, and escalation logic |
| Function Definitions | `functions.yaml`           | Backend API calls, parameters, and outputs |
| Deployment / Assembly Metadata | `assemble.yaml`           | Combines agent + functions, maps intents to functions, slot → parameter mapping, and validation warnings/errors |
| Example Input → Output | Python script & YAML files | Demonstrates natural language request to generated agent and functions output |
| Minimal Prototype | `main.py`                  | Orchestrates stages, calls LLM, parses JSON, generates `agent.yaml`, `functions.yaml`, and `assemble.yaml` |
## 🧪 Getting Started

# Clone the repo
```bash
  git clone <path>
````
 Ensure you have Python **>=3.10 <=3.13** installed on your system to install CrewAI.
# Install dependencies
```bash
  pip install -r requirements.txt
````
### Customizing

**Add your `
groq_API_KEY` in .env file, add `groq_MODEL` into main.py **

- Modify `main.py` to add custom inputs instructions

# Run the Code
```bash
  python main.py
````
OR<br>

run this from the root folder of your project:
    
