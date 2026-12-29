from pathlib import Path

from pydantic import BaseModel
from pydantic_ai import Agent, ModelSettings, DeferredToolRequests
from pydantic_ai.mcp import MCPToolset
from pydantic_ai.models.ollama import OllamaModel
from pydantic_ai.providers.ollama import OllamaProvider
from bank_data import find_account, enrollments



file_path = Path(".agents/skill")
skills = {}
for file in file_path.glob("*/SKILL.md"):
    skill_obj = {
        'name': "",
        'description': "",
    }
    file_text = file.read_text()
    file_text_max_split = file_text.split("---", 2)
    file_lines = file_text_max_split[1].splitlines()
    for line in file_lines:

        if not line.strip():
            continue

        file_colon = line.split(":", 1)


        file_colon_strip_name = file_colon[0].strip()
        file_colon_split_description = file_colon[1].strip()


        skill_obj[file_colon_strip_name] = file_colon_split_description

    skills[skill_obj["name"]] = {"description": skill_obj["description"], "body": file_text_max_split[2].strip()}


skills_lines = []


for name, info in skills.items():
    skill_str = f"{name}: {info['description']}"
    skills_lines.append(skill_str)

skills_text = "\n".join(skills_lines)




class AccountInformation(BaseModel):
    accountId: int
    name: str
    balance: int
    past_days_due: int

class EligibleStatus(BaseModel):
    eligible: bool
    reason: str


toolsets_mcp = MCPToolset('http://localhost:8000/mcp')

model = OllamaModel(
    'qwen3.5:4b', provider=OllamaProvider(base_url='http://localhost:11434/v1')
)

def prep_skill(file):
    dir_path = Path(file)

    if not dir_path.is_dir():
        return ValueError("File not found")
    else:
        glob_result = dir_path.glob("*/SKILL.md")
        list_item = []
        for file in glob_result:
            current_file = file.read_text()
            file_builder = {
                "file_name": file.name,
                "text": current_file,
            }
            list_item.append(file_builder)

        return list_item

agent = Agent(model, toolsets=[toolsets_mcp] , instructions=("Assist with questions about account questions as normal but for any policy question use the search tool. \n Answer only from what it answers make sure to cite the file section and the answer. \n If the text doesnt answer the question say the policy doesnt cover it \n For any questions about fees, waivers, APRs, plans or programs, always call the search tool before answering \n never say the policy doesn't cover something unless you searched and the results don't mention it \n Never ask the customer to search or use tools. Use them yourself. \n If a question has several parts, use every tool needed for all parts before answering \n If a request matches one of the skills, call load_skill first, before any other tool. \n Available skills, call load_skill with the skill's name before handling these situations: " + skills_text), model_settings=ModelSettings(extra_body={'reasoning_effort': 'none'}), output_type=[str, DeferredToolRequests])

@agent.tool_plain()
def load_skill(name_skill: str):
    """Returns the step-by-step instructions for one of the listed skills. Call it before handling a situation a skill covers.

        Args:
            name_skill: the name of the skill to load for example enrollment-procedure
    """

    if skills.get(name_skill):
        return skills[name_skill]["body"]

    return "Unknown skill."



@agent.tool_plain(requires_approval=True)
def enroll_in_repayment_plan(account_id: int, plan: str):
    """Enrolls an account in RP-12 or RP-24 only when customer explicitly asks to enroll and needs approval
     Returns status, plan, reason call it only after the skill is loaded and the customer has agreed to the terms

    Args:
        account_id: Account ID for example 12345
        plan: The payment plan for enrollment for example RP-12 or RP-24
    """

    account = find_account(account_id)

    enrolled_account = next((enrolled for enrolled in enrollments if enrolled['accountId'] == account_id), None)

    if enrolled_account is not None:
        return_account = {
            "accountId": enrolled_account["accountId"],
            "status": "refused",
            "plan": enrolled_account["plan"],
            "reason": f"This account is already enrolled for the {enrolled_account["plan"]}"
        }
        return return_account

    if account is not None and isinstance(account, str) is not True:

        if plan == "RP-12":
            if account['past_days_due'] >= 30:
                enrollment= {
                    "accountId": account_id,
                    "status" : "enrolled",
                    "plan": plan,
                    "reason": f"This account qualifies for the {plan} enrollment"
                }
                enrollments.append(enrollment)
                return enrollment

        if plan == "RP-24":
            if account['past_days_due'] >= 60 and account['balance'] >= 5000:
                enrollment= {
                    "accountId": account_id,
                    "status" : "enrolled",
                    "plan": plan,
                    "reason": f"This account qualifies for the {plan} enrollment"
                }
                enrollments.append(enrollment)

                return enrollment

    enrollment = {
        "accountId": account_id,
        "status": "refused",
        "plan": plan,
        "reason": f"This account does not qualify for the {plan} enrollment"
    }
    return enrollment



if __name__ == "__main__":
    print(agent.run_sync("Is account 12345 eligible for RP-12, and what APR would they get?").all_messages())