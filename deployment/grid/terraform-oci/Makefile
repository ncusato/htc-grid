# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

TF_SRCS := $(wildcard *.tf)

.PHONY: init plan apply auto-apply destroy auto-destroy fmt validate reset

init:
	terraform init

plan: $(TF_SRCS)
	terraform plan -var-file $(GRID_CONFIG)

apply: $(TF_SRCS)
	terraform apply -var-file $(GRID_CONFIG)

auto-apply: $(TF_SRCS)
	terraform apply -auto-approve -no-color -var-file $(GRID_CONFIG)

destroy:
	terraform destroy -var-file $(GRID_CONFIG)

auto-destroy:
	terraform destroy -auto-approve -no-color -var-file $(GRID_CONFIG)

fmt:
	terraform fmt

validate:
	terraform validate

reset:
	rm -rf .terraform

get-agent-configuration:
	@terraform output -raw agent_config

get-public-api-url:
	@terraform output -raw public_api_gateway_url
