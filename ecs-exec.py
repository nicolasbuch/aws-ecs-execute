#!/usr/bin/env python3
import boto3
import subprocess
import sys
import argparse
from datetime import datetime, timezone
import inquirer
from colorama import init, Fore, Style
from botocore.exceptions import ClientError

# Initialize colorama
init(autoreset=True)


def humanize_time(ts):
    now = datetime.now(timezone.utc)
    delta = now - ts
    minutes = int(delta.total_seconds() / 60)
    if minutes < 1:
        return "just now"
    elif minutes < 60:
        return f"{minutes} min ago"
    elif minutes < 1440:
        return f"{int(minutes / 60)} hrs ago"
    else:
        return f"{int(minutes / 1440)} days ago"


def fetch_running_tasks(cluster_name, service_name, region):
    ecs = boto3.client('ecs', region_name=region)

    print(f"🔍 Fetching running tasks for service '{service_name}' in cluster '{cluster_name}' (region: {region})…")

    try:
        task_arns = ecs.list_tasks(
            cluster=cluster_name,
            serviceName=service_name,
            desiredStatus='RUNNING'
        )['taskArns']
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'ClusterNotFoundException':
            print(f"{Fore.RED}❌ Cluster '{cluster_name}' not found in region '{region}'.{Style.RESET_ALL}")
            sys.exit(1)
        elif error_code == 'ServiceNotFoundException':
            print(f"{Fore.RED}❌ Service '{service_name}' not found in cluster '{cluster_name}'.{Style.RESET_ALL}")
            sys.exit(1)
        else:
            raise

    if not task_arns:
        print("❌ No running tasks found.")
        sys.exit(1)

    tasks = ecs.describe_tasks(
        cluster=cluster_name,
        tasks=task_arns
    )['tasks']

    task_choices = []
    for t in tasks:
        task_id = t['taskArn'].split("/")[-1]
        container_names = [c['name'] for c in t['containers']]
        started_at = t['startedAt']

        task_choices.append({
            'taskArn': t['taskArn'],
            'taskId': task_id,
            'containers': container_names,
            'startedAt': started_at
        })

    return task_choices


def prompt_user_selection(tasks):
    # Auto-select task if only one
    if len(tasks) == 1:
        selected_task = tasks[0]
        print(f"{Fore.CYAN}✅ Auto-selected task (1 available):{Style.RESET_ALL} {selected_task['taskId'][:12]}")
    else:
        task_choices = []

        for i, t in enumerate(tasks):
            task_id = t['taskId']
            rel_time = humanize_time(t['startedAt'])
            num_containers = len(t['containers'])

            label = (
                f"{Fore.CYAN}🆔 {task_id[:12]}{Style.RESET_ALL}  "
                f"{Fore.YELLOW}⏱ {rel_time}{Style.RESET_ALL}  "
                f"{Fore.GREEN}📦 {num_containers} container(s){Style.RESET_ALL}"
            )
            task_choices.append(f"{i + 1}. {label}")

        task_question = [
            inquirer.List(
                'task',
                message=f"{Fore.MAGENTA}Select a task to exec into:{Style.RESET_ALL}",
                choices=task_choices
            )
        ]
        task_answer = inquirer.prompt(task_question)
        selected_index = int(task_answer['task'].split(".")[0]) - 1
        selected_task = tasks[selected_index]

    # Auto-select container if only one
    containers = selected_task['containers']
    if len(containers) == 1:
        container_name = containers[0]
        print(f"{Fore.CYAN}✅ Auto-selected container (1 available):{Style.RESET_ALL} {container_name}")
    else:
        container_question = [
            inquirer.List(
                'container',
                message=f"{Fore.MAGENTA}Choose a container:{Style.RESET_ALL}",
                choices=containers
            )
        ]
        container_answer = inquirer.prompt(container_question)
        container_name = container_answer['container']

    return selected_task['taskId'], container_name


def run_exec(cluster_name, task_id, container_name, region):
    print(f"\n🛰️  Running: {Fore.BLUE}aws ecs execute-command --task {task_id} --container {container_name} (region: {region}){Style.RESET_ALL}\n")
    cmd = [
        "aws", "ecs", "execute-command",
        "--cluster", cluster_name,
        "--task", task_id,
        "--container", container_name,
        "--interactive",
        "--command", "su",
        "--region", region
    ]
    subprocess.run(cmd)


def main():
    parser = argparse.ArgumentParser(
        description="Interactively exec into an ECS task container."
    )
    parser.add_argument("cluster", help="ECS cluster name")
    parser.add_argument("service", help="ECS service name")
    parser.add_argument("--region", help="AWS region name (default: from AWS config)", default=None)

    args = parser.parse_args()

    region = args.region or boto3.Session().region_name
    if not region:
        print(f"{Fore.RED}❌ No region provided and no default found in your AWS config.{Style.RESET_ALL}")
        sys.exit(1)

    tasks = fetch_running_tasks(args.cluster, args.service, region)
    task_id, container_name = prompt_user_selection(tasks)
    run_exec(args.cluster, task_id, container_name, region)


if __name__ == "__main__":
    main()
