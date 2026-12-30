# aws-codedeploy-static-site

A two-page static site, packaged so that AWS CodeDeploy can install it on an EC2 Linux instance and serve it with Apache.

It started in 2019 as a college exercise in getting from a Git push to a running web server. The starting point was AWS's `SampleApp_Linux` bundle (Apache-2.0, see `LICENSE.txt`).

This was the second of three attempts on the same afternoon. The other two are kept as well: [the first](https://github.com/harshmasters07/aws-codedeploy-first-attempt-2019), and [the third](https://github.com/harshmasters07/aws-codedeploy-static-site-2019), where the second page comes from.

## How it works

CodeDeploy follows `appspec.yml` in this order:

| Step | Script | What it does |
|---|---|---|
| ApplicationStop | `stop_server.sh` | Stops Apache if it is running. CodeDeploy runs the copy from the previous deployment, before it downloads the new files, so the first deployment skips this step |
| BeforeInstall | `install_dependencies.sh` | Installs Apache with `dnf`, or `yum` on Amazon Linux 2 |
| *(files copied)* | | `index.html` and `about.html` go to `/var/www/html/` |
| ApplicationStart | `start_server.sh` | Starts Apache now and on every reboot |
| ValidateService | `validate_service.sh` | Requests the home page and fails the deployment if it does not answer |

## Run the tests

No AWS account is needed. The hooks run against stub commands, so nothing is installed or started.

```bash
pip install -r requirements-dev.txt
pytest
```

## Deploy it

You need an EC2 instance with the CodeDeploy agent, plus a CodeDeploy application, a deployment group and an S3 bucket. The instance needs an IAM instance profile that can read the bucket, and the deployment group needs a CodeDeploy service role.

```bash
aws deploy push --application-name <app> --s3-location s3://<bucket>/site.zip --source .
```

The command prints the `aws deploy create-deployment` call to run next.

## What changed in 2026

- The files moved from `SampleApp_Linux/` to the top folder, where CodeDeploy looks for `appspec.yml`.
- The second page came over from the third attempt. Its entry in `appspec.yml` was invalid YAML there and is correct here.
- `stop_server` had spaces around `=`, so Apache was never stopped.
- Apache started before the files were copied. It now starts afterwards, and a final check confirms the site answers.
- `service` and `yum` became `systemctl` and `dnf`, for Amazon Linux 2023.
- Added tests, ShellCheck and a GitHub Actions workflow.

I did this work with Claude Code.

## Trade-offs

- The site is down during a deployment, from ApplicationStop until ApplicationStart. For a real static site, S3 with CloudFront is cheaper and simpler. EC2 is used here to practise the deployment lifecycle.
- HTTP only: TLS belongs on a load balancer or CloudFront.
- The 2026 hooks are tested with stubs and have not been run on a live instance.
