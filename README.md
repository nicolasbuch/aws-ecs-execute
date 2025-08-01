# aws-ecs-execute
A Python CLI tool that simplifies working with `aws ecs execute-command` for ECS/Fargate containers.

## 🚀 Features
- Interactive selection of ECS tasks and containers
- Colorized terminal prompts
- Supports region specification
- Uses `su` by default for container login

## 📦 Installation
Clone this repository and use the script directly or add it to your `PATH` for even more convenience.
Make the script executable and add it to your `PATH`

```bash
git clone https://github.com/nicolasbuch/aws-ecs-execute.git
cd aws-ecs-execute
pip install -r requirements.txt
```

Add script to `PATH`. This enables you to use it from anywhere (optional, but recommended)
```bash
sudo ln -s $(pwd)/ecs-exec.py /usr/local/bin/ecs-exec
```

Dependencies:
- `boto3`
- `colorama`
- `inquirer`

## 🔧 Usage

```bash
python ecs-exec.py <cluster-name> <service-name> [--region <region>]
```

### Example

```bash
python ecs-exec.py amazing-cluster webserver-service --region eu-west-1
```

The script will:
- Fetch all running tasks for the given cluster and service
- Prompt you to select a task (if more than one)
- Prompt you to select a container (if more than one)
- Execute `aws ecs execute-command` into the container using `su`

## 💡 Requirements
Make sure you have:
- AWS CLI configured (`aws configure`)
- Permissions for `ecs:ListTasks`, `ecs:DescribeTasks`, and `ecs:ExecuteCommand`
- ECS Exec enabled on the cluster

## 🧪 Development Notes
- Developed for and tested on macOS with AWS Fargate

## 📄 License
MIT License
