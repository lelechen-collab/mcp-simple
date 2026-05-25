pipelineJob("mcp-simple-pipeline") {
    description("MCP Simple CI/CD Pipeline")

    parameters {
        stringParam("DOCKER_USERNAME", "", "Docker Hub Username")
        booleanParam("DEPLOY_TO_K3S", false, "Deploy to K3s")
        choiceParam("BRANCH", ["main", "develop", "release/*"], "Git Branch")
    }

    triggers {
        githubPush()
        cron("H H * * *")
    }

    definition {
        cps {
            scriptPath("deploy/Jenkinsfile")
        }
    }

    logRotator {
        daysToKeep(30)
        numToKeep(50)
    }

    concurrentBuild(false)
    disabled(false)
}
