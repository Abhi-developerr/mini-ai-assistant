import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver


connection = sqlite3.connect(
    "chatbot.db",
    check_same_thread=False
)

checkpointer = SqliteSaver(connection)


def get_all_threads():

    thread_ids = set()

    for checkpoint in checkpointer.list(None):

        thread_id = checkpoint.config[
            "configurable"
        ]["thread_id"]

        thread_ids.add(thread_id)

    return sorted(thread_ids)