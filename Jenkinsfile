
pipeline {
    agent any

    stages {

        stage('Checkout') {
            steps {
                echo 'CareConnect source code checked out'
            }
        }

        stage('Check Docker') {
            steps {
                bat 'docker --version'
            }
        }

        stage('Build Docker Image') {
            steps {
                bat 'docker build -t careconnect:jenkins .'
            }
        }

        stage('Deploy Application') {
            steps {
                withCredentials([
                    string(
                        credentialsId: 'careconnect-db-password',
                        variable: 'MYSQL_PASSWORD'
                    )
                ]) {
                    bat '''
                    docker rm -f careconnect-deploy
                    docker run -d --restart unless-stopped -p 5002:5000 --name careconnect-deploy -e MYSQL_PASSWORD="%MYSQL_PASSWORD%" -e DB_HOST="host.docker.internal" -e DB_USER="careconnect_app" careconnect:jenkins
                    '''
                }
            }
        }

        stage('Verify Database') {
            steps {
                bat '''
                docker exec careconnect-deploy python -c "import sys; from database.db import get_connection; c=get_connection(); print('DATABASE CONNECTED' if c else 'DATABASE FAILED'); c.close() if c else None; sys.exit(0 if c else 1)"
                '''
            }
        }
    }

    post {
        success {
            echo 'CareConnect CI/CD pipeline completed successfully!'
        }

        failure {
            echo 'CareConnect CI/CD pipeline failed. Check the console output.'
        }
    }
}
