from pathlib import Path
from embeddingtest import read_file, chunk_setter, search_chunk, chat_response_req
from rank_bm25 import BM25Okapi
import re


list_text = read_file(f"{Path(__file__).parent}/files")
chunk_list_items = []
for item in list_text:
    file_chunks = chunk_setter(item["file_name"], item["text"])
    chunk_list_items.extend(file_chunks)

chunk_single_list = []
for item in chunk_list_items:
    chunk_single_list.append(item["heading"] + "\n" + item["section_text"])

def tokenize_helper(token_value: str):
    lower_case = token_value.lower()
    remove_pun = re.sub(r"[^\w\s-]", " ", lower_case)
    pun_split = remove_pun.split()
    return pun_split

token_list = []
for chunk in chunk_single_list:
    tokenized_chunk = tokenize_helper(chunk)
    token_list.append(tokenized_chunk)

bm25_index = BM25Okapi(token_list)


guy_account = dict(accountId=12345, name="Guy", balance=10000, past_days_due=30)
person_account = dict(accountId=22356, name="person", balance=50000, past_days_due=0)
lady_account = dict(accountId=55456, name="Guy", balance=20000, past_days_due=60)

enrollments = []


accounts = [
    guy_account,
    person_account,
    lady_account
]


def set_eligible_status(status, reason):
    eligible_status = {
        "eligible": status,
        "reason": reason
    }
    return eligible_status

def find_account(account_id:int):
    """Find the account when account id is provided"""
    for account in accounts:
        if account["accountId"] == account_id:
            return account
    return "Error no such account"

def find_eligible_status(account_id:int):
    """Return an eligible account"""

    eligible_account = find_account(account_id)
    if isinstance(eligible_account, dict):
        if eligible_account["past_days_due"] >= 30:
            return set_eligible_status(True, "This account is 30+ days past due")
        else:
            return set_eligible_status(False, f"This account is {eligible_account['past_days_due']} days past due")
    else:
        return set_eligible_status(False, "This account does not exist")

def rerank_score(question: str, passage: str) -> float:
    json_rank_body = {
        "model": "qwen3.5:4b",
        "stream": False,
        "think": False,
        "options": {"temperature": 0},
        "messages": [
            {
                "role": "system",
                "content": "You judge whether a passage helps answer a question. Reply with only a number from 0 to 10, where 10 means the passage directly answers the question"
            },
            {
                "role": "user",
                "content": f"Question: {question} \n Passage: {passage}",
            }

        ]
    }

    rank_messages = chat_response_req(json_rank_body)

    rank_message = rank_messages["message"]["content"]

    rank_num = rank_message.strip()

    try:
        return float(rank_num)
    except ValueError:
        return 0




def find_policy_list(search_query:str):
    """Search policies based on search query fees, fee waivers, APRs, repayment plans, hardship programs, escalation"""
    tokenizer = tokenize_helper(search_query)
    bm25_scores = bm25_index.get_scores(tokenizer)

    bm25_rank = sorted(range(len(bm25_scores)), key=lambda k: bm25_scores[k], reverse=True)

    policies = search_chunk(search_query, chunk_list_items, len(chunk_list_items))
    policy_list = []
    ranked_policy = []

    for policy_item in policies:
        ranked_policy.append(policy_item["index"])


    fused_scores = {}
    fused_list = [bm25_rank, ranked_policy]

    for ranking in fused_list:
        for rank, chunk_index in enumerate(ranking, start=1):
            fused_scores[chunk_index] = fused_scores.get(chunk_index, 0) + 1/(60 + rank)

    top_indexes = sorted(fused_scores, key=lambda k : fused_scores[k], reverse=True)

    candidates = top_indexes[:6]

    scored_candidates = []

    for candidate in candidates:
        chunk_candidate = chunk_list_items[candidate]
        passage_text = chunk_candidate["heading"] + "\n" + chunk_candidate["section_text"]
        rank_score = rerank_score(search_query, passage_text)
        scored_candidates.append((candidate, rank_score))


    sorted_scores = sorted(scored_candidates, key=lambda k: k[1], reverse=True)

    for chunk_index, score in sorted_scores[:3]:


        chunk_item = chunk_list_items[chunk_index]

        policy = {
            "file_name": chunk_item["file_name"],
            "heading": chunk_item["heading"],
            "section_text": chunk_item["section_text"],
        }

        policy_list.append(policy)


    return policy_list
