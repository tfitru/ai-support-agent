import httpx
import math
from pathlib import Path



def chat_response(json_message):
    url = "http://localhost:11434/api/embed"
    res = httpx.post(url, json=json_message, timeout=60.0)
    data = res.json()
    return data

def chat_response_req(json_message_req):
    url = "http://localhost:11434/api/chat"
    res = httpx.post(url, json=json_message_req, timeout=60.0)
    data = res.json()
    return data


def calculat_similarity(embedding1, embedding2):
    cal = zip(embedding1, embedding2)
    dot = 0
    embedding_one = 0
    embedding_two = 0
    for a, b in cal:
        dot += a * b

    for embedding in embedding1:
        embedding_one += embedding * embedding
    for embeddings in embedding2:
        embedding_two += embeddings * embeddings

    embedding_one = math.sqrt(embedding_one)
    embedding_two = math.sqrt(embedding_two)

    return dot / (embedding_one * embedding_two)


def read_file(file_to_read):

    dir_path = Path(file_to_read)

    if not dir_path.is_dir():
        return ValueError("File not found")
    else:
        glob_result = dir_path.glob("*.md")
        list_item = []
        for file in glob_result:
            current_file = file.read_text()
            file_builder = {
                "file_name": file.name,
                "text": current_file,
            }
            list_item.append(file_builder)

        return list_item


def chunk_setter(file_name, text):
    chunk_list = []
    current_heading = None
    current_section_list = []

    split_text = text.splitlines()

    for line in split_text:
        if line.startswith("## "):
            if current_heading is not None:
                section_text = "\n".join(current_section_list)
                chunk = {
                    "file_name": file_name,
                    "heading": current_heading,
                    "section_text": section_text,
                }
                chunk_list.append(chunk)
            current_heading = line.removeprefix("## ")
            current_section_list=[]
        else:
            current_section_list.append(line)


    if current_heading is not None:
        section_text = "/n".join(current_section_list)
        chunk = {
            "file_name": file_name,
            "heading": current_heading,
            "section_text": section_text,
        }
        chunk_list.append(chunk)

    return chunk_list


def search_chunk(question, chunks, results_to_return=3):
    enumerate(chunks)
    req_body = {
        "model": "qwen3-embedding:0.6b",
        "input" : question,
    }

    res_body_vector = chat_response(req_body)["embeddings"][0]

    results_list = []
    for index, chunk_item in enumerate(chunks):
        value = calculat_similarity(res_body_vector, chunk_item["vector"])
        results_value = {
            "chunk": chunk_item,
            "value": value,
            "index": index,
        }
        results_list.append(results_value)
    result_list_sorted = sorted(results_list, key=lambda x: x["value"], reverse=True)

    return result_list_sorted[:results_to_return]


def question_list(file_to_question):
    dir_path = Path(file_to_question)
    question_list_result = []
    if not dir_path.is_file():
        return ValueError("File not found")
    else:
        text_to_read = dir_path.read_text()
        split_lines = text_to_read.splitlines()
        for line in split_lines:
            if line.startswith("|"):
                sep_line = line.split("|")
                if sep_line[1].strip().isdigit():
                    question = {
                        "number": sep_line[1].strip(),
                        "question": sep_line[2].strip(),
                        "expected_section": sep_line[3].strip(),
                    }
                    question_list_result.append(question)
                else:
                    continue
            else:
                continue
        return question_list_result





# list_text = read_file("files")
# chunk_list_items = []
# for item in list_text:
#     file_chunks = chunk_setter(item["file_name"], item["text"])
#     chunk_list_items.extend(file_chunks)
#
# chunk_single_list = []
# for item in chunk_list_items:
#     chunk_single_list.append(item["heading"] + "\n" + item["section_text"])
#
# json_body = {
#     "model": "qwen3-embedding:0.6b",
#     "input" : chunk_single_list,
# }
#
# chat_res = chat_response(json_body)
# embedding_only = chat_res["embeddings"]
#
# for chunk, vector in zip(chunk_list_items, embedding_only):
#     chunk["vector"] = vector
#
# question_list_final = question_list("questions/retrieval_test_questions.md")
#
# for question in question_list_final:
#     print(search_chunk(question["question"], chunk_list_items))
