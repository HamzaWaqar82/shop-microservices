// CI/CD pipeline for Mini Shop: three microservices on Kubernetes
def services = ['catalog', 'orders', 'web']

pipeline {
    agent any

    triggers {
        // Start a build when the GitHub webhook reports a push
        githubPush()
    }

    parameters {
        booleanParam(name: 'KEEP_RUNNING', defaultValue: false,
            description: 'Skip the cleanup, so the application and its monitoring stay available')
        string(name: 'CLEANUP_DELAY_MINUTES', defaultValue: '5',
            description: 'How long to wait before the cleanup')
    }

    options {
        skipDefaultCheckout()
        disableConcurrentBuilds()
        timestamps()
        timeout(time: 90, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    environment {
        REGISTRY     = 'hamzahwaqar'
        TAG          = "${BUILD_NUMBER}"
        PYTHON_IMAGE = 'python:3.13-slim'
        COMPOSE      = "docker compose -p shop-test -f docker-compose.test.yml --profile test"
    }

    stages {
        stage('1. Code Fetch') {
            steps {
                script {
                    def source = checkout scm
                    sh 'rm -rf reports build && mkdir -p reports/unit reports/functional build'
                    echo """Repository: ${source.GIT_URL}
Branch:     ${source.GIT_BRANCH}
Commit:     ${source.GIT_COMMIT}
Checkout:   successful"""
                }
                sh 'git log -1 --format="Author:     %an%nMessage:    %s"'
            }
        }

        stage('2. Code Build') {
            steps {
                script {
                    // Each service is built in its own Python container, at the same time
                    parallel(services.collectEntries { name -> [name, {
                        docker.image(PYTHON_IMAGE).inside('-e HOME=/tmp') {
                            sh """
                                cd services/${name}
                                python -m venv .venv
                                .venv/bin/pip install --quiet --disable-pip-version-check \
                                    -r requirements.txt pytest==9.2.0
                                .venv/bin/pip check
                                .venv/bin/python -m compileall -q *.py
                                .venv/bin/python -c "import app"
                                echo "${name}: build successful"
                            """
                        }
                    }] })
                }
            }
        }

        stage('3. Unit Tests') {
            steps {
                script {
                    parallel(services.collectEntries { name -> [name, {
                        docker.image(PYTHON_IMAGE).inside('-e HOME=/tmp') {
                            sh """
                                cd services/${name}
                                .venv/bin/python -m pytest -v -p no:cacheprovider \
                                    -o junit_suite_name=${name} \
                                    --junitxml=../../reports/unit/${name}.xml
                            """
                        }
                    }] })
                }
            }
            post {
                always { junit 'reports/unit/*.xml' }
            }
        }

        stage('4. Docker Images') {
            steps {
                script {
                    services.each { name ->
                        docker.build("${REGISTRY}/shop-${name}:${TAG}", "services/${name}")
                    }
                    // Log in with the access token stored in Jenkins, then push both tags
                    docker.withRegistry('', 'dockerhub') {
                        services.each { name ->
                            def image = docker.image("${REGISTRY}/shop-${name}:${TAG}")
                            image.push()
                            image.push('latest')
                        }
                    }
                }
                sh 'docker images --filter "reference=$REGISTRY/shop-*"'
            }
        }

        stage('5. Functional Tests') {
            steps {
                // Start a temporary copy of the application from the new images and test it
                sh '''
                    export TEST_USER="$(id -u):$(id -g)"
                    $COMPOSE build --quiet selenium
                    $COMPOSE run --rm selenium
                '''
            }
            post {
                always {
                    sh '$COMPOSE logs --no-color > reports/functional/services.log 2>&1 || true'
                    sh '$COMPOSE down --volumes --remove-orphans'
                    junit 'reports/functional/report.xml'
                    // Holds a screenshot of every failed test
                    archiveArtifacts artifacts: 'reports/functional/**'
                }
            }
        }

        stage('6. Kubernetes Deployment') {
            steps {
                // Put the image names of this build into the Kubernetes files
                sh '''
                    mkdir -p build/k8s
                    for file in k8s/app/*.yaml; do
                        sed -e "s|REGISTRY/|$REGISTRY/|" -e "s|TAG|$TAG|" "$file" \
                            > "build/k8s/$(basename "$file")"
                    done
                    kubectl apply -f build/k8s/namespace.yaml
                '''
                // The database login comes from Jenkins and is never stored in GitHub
                withCredentials([usernamePassword(credentialsId: 'shop-db',
                        usernameVariable: 'DB_USER', passwordVariable: 'DB_PASSWORD')]) {
                    sh '''
                        set +x
                        printf 'POSTGRES_DB=shop\nPOSTGRES_USER=%s\nPOSTGRES_PASSWORD=%s\n' \
                                "$DB_USER" "$DB_PASSWORD" \
                            | kubectl create secret generic shop-db --namespace shop \
                                --from-env-file=/dev/stdin --dry-run=client -o yaml \
                            | kubectl apply -f -
                    '''
                }
                sh '''
                    kubectl apply -f build/k8s
                    for name in db catalog orders web; do
                        kubectl -n shop rollout status "deployment/$name" --timeout=240s
                    done
                    kubectl -n shop get deployments,pods,services,hpa,pvc -o wide
                '''
                // Check each service: web from outside, the other two from inside the cluster
                sh '''
                    url="http://$(docker inspect -f '{{.NetworkSettings.Networks.minikube.IPAddress}}' minikube):30090"
                    curl -fsS --retry 10 --retry-delay 2 --retry-all-errors "$url/health"
                    curl -fsS "$url/health" | grep -q "\\"$TAG\\""
                    curl -fsS "$url/" | grep -q "Wireless mouse"
                    curl -fsS "$url/orders" | grep -q "Latest orders"
                    for address in catalog:5001 orders:5002; do
                        kubectl -n shop exec deployment/web -- python -c \
                            "import urllib.request as u; print('$address', u.urlopen('http://$address/ready').read().decode())"
                    done
                    echo "The application and all its services are working"
                '''
            }
        }

        stage('7. Prometheus and Grafana') {
            steps {
                sh 'kubectl apply -f k8s/monitoring/namespace.yaml'
                withCredentials([string(credentialsId: 'grafana-admin', variable: 'GRAFANA_PASSWORD')]) {
                    sh '''
                        set +x
                        printf 'password=%s\n' "$GRAFANA_PASSWORD" \
                            | kubectl create secret generic grafana-admin --namespace monitoring \
                                --from-env-file=/dev/stdin --dry-run=client -o yaml \
                            | kubectl apply -f -
                    '''
                }
                sh '''
                    kubectl apply -k k8s/monitoring
                    for name in prometheus kube-state-metrics grafana; do
                        kubectl -n monitoring rollout status "deployment/$name" --timeout=240s
                    done

                    # Create some traffic, then check that its metrics reached Prometheus
                    load/run.sh "build-$BUILD_NUMBER" 10 40
                    node="$(docker inspect -f '{{.NetworkSettings.Networks.minikube.IPAddress}}' minikube)"
                    curl -fsS "http://$node:30900/api/v1/targets?state=active" \
                        | jq -r '.data.activeTargets[] | "\\(.health)  \\(.labels.job)  \\(.labels.pod // .labels.instance)"'
                    curl -fsS "http://$node:30900/api/v1/query" --data-urlencode \
                        'query=sum(flask_http_request_total{app="web"})' \
                        | jq -e '.data.result[0].value[1] | tonumber > 0'
                    curl -fsS "http://$node:30300/api/dashboards/uid/shop" | jq -e .dashboard.title
                '''
                archiveArtifacts artifacts: 'reports/load/**'
            }
        }

        stage('8. Cleanup') {
            when { expression { !params.KEEP_RUNNING } }
            steps {
                echo "Waiting ${params.CLEANUP_DELAY_MINUTES} minutes, so the application and dashboards can be checked"
                sleep(time: params.CLEANUP_DELAY_MINUTES.toInteger(), unit: 'MINUTES')
                sh '''
                    # Kubernetes: application, autoscalers, storage and monitoring
                    kubectl delete -k k8s/monitoring --ignore-not-found --timeout=180s
                    kubectl delete -f build/k8s --ignore-not-found --timeout=180s
                    docker exec minikube rm -rf /data/shop-db

                    # Docker: containers and images of this application
                    docker ps -aq --filter "label=com.docker.compose.project=shop-test" | xargs -r docker rm -f
                    for name in catalog orders web; do
                        docker images -q "$REGISTRY/shop-$name" | sort -u | xargs -r docker rmi -f
                    done
                    docker images -q shop-functional-tests | sort -u | xargs -r docker rmi -f
                    docker exec minikube sh -c "crictl images -o json" \
                        | jq -r '.images[].repoTags[]? | select(contains("/shop-"))' \
                        | xargs -r docker exec minikube crictl rmi

                    echo "Left in Kubernetes:"
                    kubectl get namespaces
                    kubectl get pv
                '''
            }
        }
    }

    post {
        failure {
            // Help with finding the cause when the deployment is what failed
            sh 'kubectl -n shop get pods,events 2>/dev/null | tail -40 || true'
        }
    }
}
