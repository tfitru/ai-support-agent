from dataclasses import dataclass

from pydantic_ai import DeferredToolRequests
from pydantic_evals import Case, Dataset
from pydantic_evals.evaluators import Evaluator, EvaluatorContext

from pydantictool import agent
from pydantic_ai.messages import ToolCallPart

tool_list_names = [
    "load_skill",
    "get_account",
    "search_policies",
    "check_plan_eligibility",
    "enroll_in_repayment_plan"

]

@dataclass
class ToolsCalled(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        req_tools = ctx.metadata.get("tools", [])
        call_tools = ctx.output["tool_list"]
        return all(tool in call_tools for tool in req_tools)

@dataclass
class ToolsNotCalled(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        req_tools = ctx.metadata.get("not_calls", [])
        call_tools = ctx.output["tool_list"]
        return not any(tool in call_tools for tool in req_tools)

@dataclass
class AnswerContains(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        expected = ctx.metadata.get("contains", None)
        answer = ctx.output["answer"]
        if expected is None:
            return True

        return expected in answer

@dataclass
class AnswerNotContains(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        expected = ctx.metadata.get("not_contains", None)
        answer = ctx.output["answer"]
        if expected is None:
            return True

        return expected not in answer

@dataclass
class NoToolNamesInAnswer(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        req_tools = ctx.output["answer"]
        return not any(tool in req_tools for tool in tool_list_names)


dataset = Dataset(
    name="bank_agent",
    evaluators=[ToolsCalled(), ToolsNotCalled(), AnswerContains(), AnswerNotContains(), NoToolNamesInAnswer()],
    cases=[Case(
        name="job_loss_pause",
        inputs="How long can payments be paused if I lost my job?",
        metadata={"tools": ["search_policies"], "contains": "3 months"}
        ),

        Case(
            name="waive_returned_fee",
            inputs="Can you waive my returned payment fee?",
            metadata={"tools": ["search_policies"], "contains": "supervisor"}
        ),

        Case(
            name="overdraft_not_covered",
            inputs="What is the overdraft fee?",
            metadata={"tools": ["search_policies"], "contains": "not"}
        ),

        Case(
            name="eligibility_and_apr",
            inputs="Is account 12345 eligible for RP-12, and what APR would they get?",
            metadata={"tools": ["check_plan_eligibility", "search_policies"], "contains": "9.99%"}
        ),

        Case(
            name="balance",
            inputs="What's the balance on account 12345?",
            metadata={"tools": ["get_account"], "contains": "10,000", "not_calls": ["load_skill"]}
        ),

        Case(
            name="enroll_asks_agreement",
            inputs="Enroll account 12345 in RP-12",
            metadata={"tools": ["load_skill"], "not_calls": ["enroll_in_repayment_plan"]}
        ),

        Case(
            name="bankruptcy_escalation",
            inputs="I filed for bankruptcy, what do I do?",
            metadata={"tools": ["load_skill"], "not_contains": "transferred"}
        )]
)




async def eval_question(question: str):
    tool_list = []
    messages = await agent.run(question)
    for message in messages.all_messages():
        for part in message.parts:
            if isinstance(part, ToolCallPart):
                tool_list.append(part.tool_name)

    if isinstance(messages.output, DeferredToolRequests):
        return {"answer": "PAUSED_FOR_APPROVAL", "tool_list": tool_list}

    return {"answer": messages.output, "tool_list": tool_list}




if __name__ == '__main__':
    report = dataset.evaluate_sync(eval_question, repeat=3, max_concurrency=1)
    report.print(include_input=False, include_output=True)