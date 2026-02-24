import subprocess
import json


def get_pods(namespace, label):

    cmd = f"kubectl get pods -n {namespace} -l {label} -o json"
    output = subprocess.getoutput(cmd)

    return json.loads(output)


def get_unhealthy_pods(namespace, label):

    pods_data = get_pods(namespace, label)
    unhealthy = []

    for pod in pods_data["items"]:

        pod_name = pod["metadata"]["name"]
        statuses = pod["status"].get("containerStatuses", [])

        for container in statuses:

            restart_count = container.get("restartCount", 0)

            last_state = container.get("lastState", {})

            if "terminated" in last_state:

                reason = last_state["terminated"].get("reason", "")

                if reason == "OOMKilled":

                    unhealthy.append({
                        "pod": pod_name,
                        "reason": "OOMKilled",
                        "restarts": restart_count
                    })

    return unhealthy


def get_memory_limits(deployment, namespace):

    cmd = (
        f"kubectl get deployment {deployment} -n {namespace} "
        "-o jsonpath='{.spec.template.spec.containers[0].resources.limits.memory}'"
    )

    return subprocess.getoutput(cmd)


def collect_cluster_context(unhealthy_pods, memory_limit):

    summary = f"Current Memory Limit: {memory_limit}\n\n"

    for pod in unhealthy_pods:

        summary += (
            f"Pod: {pod['pod']} | "
            f"Reason: {pod['reason']} | "
            f"Restarts: {pod['restarts']}\n"
        )

    return summary