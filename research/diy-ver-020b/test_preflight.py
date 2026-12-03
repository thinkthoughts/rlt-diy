"""DIY-VER-020b unit tests for the repository-local Git metadata preflight in scripts/verify.py."""
import importlib.util,os,subprocess,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("supported_verify",Path(__file__).resolve().parents[2]/"scripts/verify.py")
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
def git(repo,*args):return v.git(repo,"-c","user.name=Fixture","-c","user.email=fixture@example.invalid","-c","commit.gpgsign=false",*args)
class Preflight(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name).resolve()
        self.repo=self.root/"repo";self.repo.mkdir();self.g=self.repo/".git";self.sentinel=self.root/"sentinel"
        subprocess.run(["/usr/bin/git","init","-q",str(self.repo)],env=v.ENV,check=True,capture_output=True)
        (self.repo/"a.txt").write_text("a\n");git(self.repo,"add","a.txt");git(self.repo,"commit","-qm","fixture")
        self.cmd="sh -c 'printf x >> "+str(self.sentinel)+"; cat'"
    def config(self,key,value):v.git(self.repo,"config","--file",str(self.g/"config"),key,value)
    def reject(self,pattern):
        with self.assertRaisesRegex(ValueError,pattern):v.preflight(self.repo)
        self.assertFalse(self.sentinel.exists(),"sentinel executed during rejected preflight")
    def test_clean_repository(self):
        f=v.preflight(self.repo);self.assertEqual(set(f),{"config","info/attributes"})
    def test_clone_shape_accepted(self):
        for k,val in (("remote.origin.url","https://example.invalid/r"),("remote.origin.fetch","+refs/heads/*:refs/remotes/origin/*"),("branch.main.remote","origin"),("branch.main.merge","refs/heads/main"),("user.name","Operator")):self.config(k,val)
        (self.g/"info").mkdir(exist_ok=True);(self.g/"info"/"attributes").write_text("# comment only\n\n")
        v.preflight(self.repo)
    def test_n2_info_attributes(self):
        self.config("filter.n2.clean",self.cmd);(self.g/"info").mkdir(exist_ok=True);(self.g/"info"/"attributes").write_text("* filter=n2\n")
        self.reject("repository metadata: info/attributes")
    def test_clean_filter_config(self):
        self.config("filter.n2.clean",self.cmd);self.reject("repository config key: filter.n2.clean")
    def test_process_filter(self):
        self.config("filter.p.process",self.cmd);self.reject("repository config key: filter.p.process")
    def test_include(self):
        inc=self.root/"inc";inc.write_text("[filter \"i\"]\n\tclean = "+self.cmd+"\n");self.config("include.path",str(inc))
        self.reject("repository config key: include.path")
    def test_include_if(self):
        self.config("includeIf.gitdir:"+str(self.g)+"/.path",str(self.root/"inc"));self.reject("repository config key: includeif.gitdir:")
    def test_core_worktree(self):
        self.config("core.worktree",str(self.root));self.reject("repository config key: core.worktree")
    def test_fsmonitor(self):
        self.config("core.fsmonitor",self.cmd);self.reject("repository config key: core.fsmonitor")
    def test_hooks_path(self):
        self.config("core.hooksPath",str(self.root));self.reject("repository config key: core.hookspath")
    def test_autocrlf(self):
        self.config("core.autocrlf","true");self.reject("repository config key: core.autocrlf")
    def test_check_stat(self):
        self.config("core.checkStat","minimal");self.reject("repository config key: core.checkstat")
    def test_textconv(self):
        self.config("diff.x.textconv",self.cmd);self.reject("repository config key: diff.x.textconv")
    def test_promisor(self):
        self.config("remote.origin.promisor","true");self.reject("repository config key: remote.origin.promisor")
    def test_extensions(self):
        self.config("core.repositoryformatversion","1");self.config("extensions.worktreeConfig","true");self.reject("repository config key: extensions.worktreeconfig")
    def test_format_version(self):
        self.config("core.repositoryformatversion","2");self.reject("core.repositoryformatversion")
    def test_bare(self):
        self.config("core.bare","true");self.reject("repository config value: core.bare")
    def test_config_worktree(self):
        (self.g/"config.worktree").write_text("[filter \"w\"]\n\tclean = "+self.cmd+"\n");self.reject("repository metadata: config.worktree")
    def test_gitfile_redirection(self):
        real=self.root/"real-gitdir";os.rename(self.g,real);self.g.write_text("gitdir: "+str(real)+"\n")
        self.reject(".git must be a directory")
    def test_git_symlink(self):
        real=self.root/"real-gitdir";os.rename(self.g,real);self.g.symlink_to(real);self.reject(".git must be a directory")
    def test_missing_git(self):
        os.rename(self.g,self.root/"moved");self.reject(".git must be a directory")
    def test_config_symlink(self):
        os.rename(self.g/"config",self.root/"cfg");(self.g/"config").symlink_to(self.root/"cfg");self.reject("symlink in .git")
    def test_info_symlink(self):
        d=self.root/"info";d.mkdir();(self.g/"info").exists() and __import__("shutil").rmtree(self.g/"info");(self.g/"info").symlink_to(d)
        self.reject("nonregular info|symlink in .git")
    def test_commondir(self):
        (self.g/"commondir").write_text(str(self.root)+"\n");self.reject("repository metadata: commondir")
    def test_alternates(self):
        (self.g/"objects"/"info").mkdir(exist_ok=True);(self.g/"objects"/"info"/"alternates").write_text(str(self.root)+"\n")
        self.reject("repository metadata: objects/info/alternates")
    def test_grafts(self):
        (self.g/"info").mkdir(exist_ok=True);(self.g/"info"/"grafts").write_text("");self.reject("repository metadata: info/grafts")
    def test_shallow(self):
        (self.g/"shallow").write_text("");self.reject("repository metadata: shallow")
    def test_modules(self):
        (self.g/"modules").mkdir();self.reject("repository metadata: modules")
    def test_gitlink(self):
        head=git(self.repo,"rev-parse","HEAD").decode().strip()
        git(self.repo,"update-index","--add","--cacheinfo","160000,"+head+",sub");self.reject("index gitlink")
    def test_fingerprint_change(self):
        before=v.preflight(self.repo);self.config("user.name","Changed");self.assertNotEqual(before,v.preflight(self.repo))
    def test_attr_nosystem(self):self.assertEqual(v.ENV["GIT_ATTR_NOSYSTEM"],"1")
if __name__=="__main__":unittest.main()
