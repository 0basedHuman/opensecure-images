terraform {
  required_providers {
    coder = {
      source  = "coder/coder"
      version = "= 2.20.0"
    }
    docker = {
      source  = "kreuzwerker/docker"
      version = "= 4.7.0"
    }
  }
}

variable "image" {
  type = string
  validation {
    condition     = can(regex("^ghcr[.]io/0basedhuman/opensecure-images/coder-workspace@sha256:[a-f0-9]{64}$", var.image))
    error_message = "Specify a reviewed Linux amd64 platform digest."
  }
}

data "coder_workspace" "me" {}

data "docker_network" "control" {
  name = "control-${data.coder_workspace.me.name}"
}

resource "coder_agent" "main" {
  os   = "linux"
  arch = "amd64"
  dir  = "/home/coder"
}

resource "docker_volume" "home" {
  name = "qa-home-${data.coder_workspace.me.id}"
}

resource "docker_container" "workspace" {
  count        = data.coder_workspace.me.start_count
  name         = "qa-${data.coder_workspace.me.name}"
  image        = var.image
  user         = "1000:1000"
  entrypoint   = ["sh", "-c", coder_agent.main.init_script]
  env          = ["CODER_AGENT_TOKEN=${coder_agent.main.token}"]
  network_mode = data.docker_network.control.name
  lifecycle {
    precondition {
      condition = (
        can(regex("^osi-qa-[a-z0-9]{8}$", data.coder_workspace.me.name)) &&
        data.docker_network.control.internal &&
        data.docker_network.control.driver == "bridge" &&
        data.docker_network.control.scope == "local"
      )
      error_message = "Require a dedicated internal local bridge for this QA workspace."
    }
  }
  capabilities {
    drop = ["ALL"]
  }
  security_opts = ["no-new-privileges:true"]
  memory        = 1024
  cpu_shares    = 512
  volumes {
    volume_name    = docker_volume.home.name
    container_path = "/home/coder"
  }
}
