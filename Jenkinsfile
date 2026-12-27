pipeline {
    agent any

    stages {

        stage('Checkout') {
            steps {
                echo 'CareConnect source code checked out from GitHub'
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

    }

    post {
        success {
            echo 'CareConnect pipeline completed successfully!'
        }

        failure {
            echo 'CareConnect pipeline failed. Check the console output.'
        }
    }
}
