# OCI Prerequisites and Environment Setup

**Pending OCI rewrite:** the commands below are inherited AWS reference material (EC2 metadata, CloudFormation, S3, and KMS). They are not OCI setup instructions. The Python 3.13 requirement below is unverified and conflicts with the 3.11 example. Use the [OCI handoff](handoff.md) for the current entry points and gaps.

This page captures the baseline setup for working with HTC-Grid in an OCI-focused workflow, including Python environment preparation, reusable shell variables, and initial infrastructure bootstrapping.

## Python and Environment Setup

HTC-Grid requires **Python 3.13**. In some workshop examples you may see a Python 3.11 path used—align with the version available in your target environment and keep it consistent across setup and runtime.

Use a virtual environment for isolation:

```bash
cd ~/environment/htc-grid
virtualenv -p /usr/bin/python3.11 venv
source ./venv/bin/activate
echo "source ~/environment/htc-grid/venv/bin/activate" >> ~/.bashrc
```

### Validate Python Environment

```bash
which python3
which python
python --version
```

Expected executables should resolve to:

- `~/environment/htc-grid/venv/bin/python3`
- `~/environment/htc-grid/venv/bin/python`

!!! warning "Fresh Environment Timing"
    In new AWS/VS Code environments, the `htc-grid` folder may take up to ~30 minutes to appear while background setup scripts complete.

## Environment Variables Setup

Run commands from:

- `~/environment/htc-grid` (recommended as `HTCGRID_ROOT`)

Define key variables:

- **TAG**: Deployment identifier (example: `main`)
- **HTCGRID_ROOT**: Local project root directory
- **HTCGRID_REGION**: Target cloud region (auto-detected with fallback)

```bash
export TAG=main
export HTCGRID_ROOT=~/environment/htc-grid
export HTCGRID_REGION=$(TOKEN=`curl -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600"` \
&& curl -H "X-aws-ec2-metadata-token: $TOKEN" -v 169.254.169.254/latest/dynamic/instance-identity/document | jq -r '.region' || "eu-west-1")

# Persist variables across terminal sessions
for var in TAG HTCGRID_ROOT HTCGRID_REGION ; do echo "export $var=$(eval "echo \"\$$var\"")" >> load_variables.sh ; done
echo "source ~/environment/htc-grid/load_variables.sh" >> ~/.bashrc
```

This pattern keeps deployment commands simple and ensures consistent configuration across sessions.

## Infrastructure Initialization (State and Artifacts)

Initialize shared infrastructure:

```bash
make init-grid-state TAG=$TAG REGION=$HTCGRID_REGION
```

This step provisions:

- Two S3 buckets for Terraform state storage
- One S3 bucket for HTC artifacts (for example, Lambda packages)
- KMS key for encryption
- CloudFormation stack outputs (bucket names, aliases, and related references)

## Validation

Confirm stack creation and outputs:

```bash
aws cloudformation describe-stacks --stack-name $TAG --region $HTCGRID_REGION
```

Use this output to verify bucket creation and foundational configuration before deploying HTC-Grid components.

## Key Takeaways

- Start with an isolated Python environment
- Persist environment variables for repeatable deployment workflows
- Bootstrap core infrastructure first (S3, KMS, and CloudFormation)
- Validate stack outputs before moving to full component deployment
