// Airtest++ Jenkins Pipeline 示例
// 将此文件放在项目根目录，Jenkins 会自动识别

pipeline {
    agent any

    environment {
        PYTHON = 'python3'
        REPORT_DIR = 'reports'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '${PYTHON} -m pip install -r requirements.txt'
            }
        }

        stage('Run Tests') {
            steps {
                sh '${PYTHON} run.py --batch'
            }
        }

        stage('Generate AI Report') {
            steps {
                // 如果配置了 AI API Key，自动生成智能分析报告
                sh '${PYTHON} -c "from core.ai_helper import ai_generate_report; print(ai_generate_report([]))" || true'
            }
        }
    }

    post {
        always {
            // 归档报告
            archiveArtifacts artifacts: 'reports/**/*.html,reports/**/*.log', allowEmptyArchive: true

            // 发布 HTML 报告
            publishHTML([
                allowMissing: false,
                alwaysLinkToLastBuild: true,
                keepAll: true,
                reportDir: 'reports',
                reportFiles: '*.html',
                reportName: 'Airtest++ Report'
            ])
        }

        failure {
            // 失败时发送通知（需要配置 webhook）
            script {
                def webhook = readYaml(file: 'config/settings.yaml').ci.webhook_url
                if (webhook) {
                    sh """
                        curl -X POST ${webhook} \
                            -H 'Content-Type: application/json' \
                            -d '{"msg_type":"text","content":{"text":"❌ Airtest++ 测试失败，请查看 Jenkins 报告"}}'
                    """
                }
            }
        }
    }
}
