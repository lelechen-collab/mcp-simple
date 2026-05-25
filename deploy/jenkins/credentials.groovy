import com.cloudbees.plugins.credentials.*
import com.cloudbees.plugins.credentials.common.*
import com.cloudbees.plugins.credentials.domains.*
import com.cloudbees.plugins.credentials.impl.*

domain = Domain.global()
store = SystemCredentialsProvider.getInstance().getStore()

dockerCreds = new UsernamePasswordCredentialsImpl(
    CredentialsProvider.SYSTEM,
    "docker-hub",
    "Docker Hub credentials",
    "your-docker-username",
    "your-docker-password"
)
store.addCredentials(domain, dockerCreds)

kubeconfigCreds = new BasicSSHUserPrivateKeyImpl(
    CredentialsProvider.SYSTEM,
    "kubeconfig",
    "K3s kubeconfig",
    UsernamePasswordCredentialsImpl.USERNAME_PASSWORD,
    "kubeconfig-user",
    "/path/to/kubeconfig",
    "",
    "K3s cluster access"
)
store.addCredentials(domain, kubeconfigCreds)
