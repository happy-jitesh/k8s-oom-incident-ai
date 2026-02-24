import time
import subprocess

from observer import (
    get_unhealthy_pods,
    get_memory_limits,
    collect_cluster_context
)

from llm_brain import llm_decide
from actions import (
    increase_memory_limit,
    restart_deployment,
    notify
)

from config import *

with open("prompts/incident_prompt.txt") as f:
    SYSTEM_PROMPT = f.read()

last_restart_time = 0


def can_restart():

    global last_restart_time

    if time.time() - last_restart_time < RESTART_COOLDOWN:
        notify("Restart cooldown active ⏳")
        return False

    last_restart_time = time.time()
    return True


def controller_loop():

    notify("AI Healing Controller Started 🚀")

    while True:

        unhealthy_pods = get_unhealthy_pods(NAMESPACE, APP_LABEL)

        if not unhealthy_pods:
            notify("Cluster healthy ✅")
            time.sleep(CHECK_INTERVAL)
            continue

        notify(f"Detected OOMKilled pods: {len(unhealthy_pods)}")

        memory_limit = get_memory_limits(DEPLOYMENT_NAME, NAMESPACE)

        cluster_context = collect_cluster_context(unhealthy_pods, memory_limit)

        notify("Sending context to Llama3 🧠")

        action = llm_decide(cluster_context, SYSTEM_PROMPT)

        notify(f"LLM Decision: {action}")

        if action == "INCREASE_MEMORY":

            notify("Increasing memory limit 🚀")

            increase_memory_limit(
                DEPLOYMENT_NAME,
                NAMESPACE,
                NEW_MEMORY_LIMIT
            )

        if can_restart():

            notify("Triggering rolling restart 🔁")

            restart_deployment(DEPLOYMENT_NAME, NAMESPACE)

            subprocess.run(
                f"kubectl rollout status deployment {DEPLOYMENT_NAME} -n {NAMESPACE}",
                shell=True
            )

            notify("Healing completed ✅")

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    controller_loop()