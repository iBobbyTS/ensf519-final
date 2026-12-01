pipeline {
  agent any

  options {
    timestamps()
    disableConcurrentBuilds()
    buildDiscarder(logRotator(numToKeepStr: '20'))
    timeout(time: 30, unit: 'MINUTES')
  }

  environment {
    DOCKERHUB_USER = 'ibobbyts'
    IMAGE_REPO     = 'ibobbyts/web-project'
    IMAGE_REF      = "ibobbyts/web-project:${BUILD_NUMBER}"
    APP_NAME       = 'web-project'
    ANSIBLE_HOST_KEY_CHECKING = 'False'
  }

  stages {
    stage('GitHub Webhook Trigger') {
      steps {
        echo "Build cause: ${currentBuild.getBuildCauses()}"
        sh 'git log -1 --pretty=format:"%h %s (%an, %ad)"'
        sh 'echo "branch: $GIT_BRANCH  commit: $GIT_COMMIT"'
      }
    }

    stage('Build Job') {
      steps {
        sh 'node --version && npm --version && bun --version'
        sh 'bun install --frozen-lockfile'
        // The prerenderer needs node:sqlite, which only the Node runtime provides,
        // so the build itself runs on Node while dependencies come from bun.
        sh 'npm run build:ci'
        sh 'echo "prerendered files: $(find build -type f | wc -l)"'
      }
    }

    stage('Automated Testing (Selenium)') {
      steps {
        sh '''
          set -e
          python3 -m venv .venv
          . .venv/bin/activate
          pip install -q -r tests/selenium/requirements.txt

          ./node_modules/.bin/vite preview --port 8787 --host 127.0.0.1 > preview.log 2>&1 &
          PREVIEW_PID=$!
          trap "kill $PREVIEW_PID 2>/dev/null || true" EXIT

          for i in $(seq 1 30); do
            curl -sf -o /dev/null http://127.0.0.1:8787/home && break
            sleep 1
          done

          BASE_URL=http://127.0.0.1:8787 HEADLESS=1 DELAY=0.5 \
            python -m unittest discover -s tests/selenium -p "test_*.py" -v
        '''
      }
    }

    stage('Docker Image Build & Push') {
      steps {
        withCredentials([usernamePassword(credentialsId: 'dockerhub', usernameVariable: 'DOCKER_USER', passwordVariable: 'DOCKER_PASS')]) {
          sh 'echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin'
          sh "docker build -t $IMAGE_REPO:$BUILD_NUMBER -t $IMAGE_REPO:v1 ."
          sh "docker push $IMAGE_REPO:$BUILD_NUMBER"
          sh "docker push $IMAGE_REPO:v1"
          sh "docker image inspect $IMAGE_REPO:$BUILD_NUMBER --format '{{.Id}}'"
        }
      }
    }

    stage('Server Deployment (Terraform)') {
      steps {
        sh '''
          set -e
          terraform -chdir=terraform init -input=false
          terraform -chdir=terraform destroy -auto-approve -input=false || true
          terraform -chdir=terraform apply -auto-approve -input=false
          terraform -chdir=terraform output
        '''
        script {
          env.SERVER_IP = sh(returnStdout: true, script: 'terraform -chdir=terraform output -raw public_ip').trim()
        }
        echo "New server: ${env.SERVER_IP}"
      }
    }

    stage('Server Configuration (Ansible)') {
      steps {
        sh '''
          set -e
          ansible-playbook -i "$SERVER_IP," ansible/provision.yml \
            -u ubuntu --private-key terraform/pipeline-key.pem
        '''
      }
    }

    stage('Container Execution') {
      steps {
        sh '''
          set -e
          SSH="ssh -i terraform/pipeline-key.pem -o StrictHostKeyChecking=no ubuntu@$SERVER_IP"
          $SSH "docker pull $IMAGE_REF && docker rm -f web-project || true"
          $SSH "docker run -d --name web-project -p 8081:80 $IMAGE_REF"
          sleep 5
          $SSH "docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'"
          $SSH "curl -s -o /dev/null -w 'container HTTP %{http_code}\n' http://localhost:8081/home"
        '''
      }
    }

    stage('Container Orchestration (Kubernetes)') {
      steps {
        sh '''
          set -e
          ssh -i terraform/pipeline-key.pem -o StrictHostKeyChecking=no ubuntu@$SERVER_IP \
            "IMAGE_REF=$IMAGE_REF bash ~/deploy-k8s-app.sh"
        '''
        script {
          env.NODEPORT = sh(returnStdout: true, script: "ssh -i terraform/pipeline-key.pem -o StrictHostKeyChecking=no ubuntu@$SERVER_IP 'kubectl get service web-project -o jsonpath={.spec.ports[0].nodePort}'").trim()
        }
        echo "Application: http://${env.SERVER_IP}:${env.NODEPORT}/home"
      }
    }
  }

  post {
    success {
      echo "Pipeline finished: http://${env.SERVER_IP}:${env.NODEPORT}/home"
    }
    failure {
      sh 'docker logout || true'
    }
  }
}
