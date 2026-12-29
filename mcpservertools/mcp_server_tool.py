from fastmcp import FastMCP
from embeddingtest import chat_response
from bank_data import chunk_list_items, chunk_single_list, find_eligible_status, find_account, find_policy_list
from typing import Annotated
from pydantic import Field


json_body = {
    "model": "qwen3-embedding:0.6b",
    "input" : chunk_single_list,
}

chat_res = chat_response(json_body)
embedding_only = chat_res["embeddings"]

for chunk, vector in zip(chunk_list_items, embedding_only):
    chunk["vector"] = vector

mcp = FastMCP("Account MCP")


@mcp.tool
def get_account(account_id: Annotated[int, Field(description="Account Id for example 12345") ]):
    """

    What it does: looks up one account by ID
    When to use it: Use it for balance or account status questions
    What it returns: Returns the name, balance, and days past due
    When not to use it: Doesn't answer policy or plan rules.

    """
    return find_account(account_id)

@mcp.tool
def check_plan_eligibility(account_id: Annotated[int, Field(description="Account Id for example 12345") ]):
    """

    What it does: checks whether an account qualifies for RP-12 and RP-24
    When to use it: Use it to check account eligibility with the days past due and balance from the account
    What it returns: Returns eligible yes/no and the reason for each plan
    When not to use it: Doesn't return APR or plan terms, use search_policies for those

    """
    return find_eligible_status(account_id)

@mcp.tool
def search_policies(search_query: Annotated[str, Field(description="Query to look through policy documents for example RP-24 APR") ]):
    """

    What it does: searches the policy documents
    When to use it: Use it for any question about fees, waivers, APRs, plan terms, programs or escalation and always before saying the policy doesn't cover something
    What it returns: Returns the top matching sections with file and section names for citing
    When not to use it: For any account information or eligibility checks this should not be used to gather that information

    """


    return find_policy_list(search_query)


if __name__ == '__main__':
    mcp.run(transport="http", port=8000)