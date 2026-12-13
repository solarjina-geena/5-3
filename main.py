"""Mini Git - CLI(REPL) 엔트리 포인트.

실행: python main.py

이 파일은 입력을 읽고, 명령을 해석하고, 결과를 출력하는 일만 한다.
탐색/정렬/인덱싱 알고리즘은 각각 별도 모듈에 있다.
"""

import random
import time

from diff_tool import diff_lines, read_lines
from graph_algorithms import find_ancestors, shortest_path, topological_order
from repository import MiniGitError, Repository
from sorting import insertion_sort, merge_sort

PROMPT = "mini-git> "
INVALID_ARGS = "Invalid args"


def tokenize(line):
    """입력 한 줄을 토큰 목록으로 나눈다.

    - 공백으로 나누되, 따옴표(" 또는 ')로 감싼 부분은 공백이 있어도 한 토큰이다.
    - --author="Bob Lee" 처럼 토큰 중간에 따옴표가 있어도 한 토큰으로 묶는다.
    - 따옴표가 닫히지 않으면 ValueError 를 낸다.
    """
    tokens = []
    current = ""
    in_token = False
    quote = None

    for char in line:
        if quote is not None:
            if char == quote:
                quote = None
            else:
                current += char
        elif char in ('"', "'"):
            quote = char
            in_token = True
        elif char.isspace():
            if in_token:
                tokens.append(current)
                current = ""
                in_token = False
        else:
            current += char
            in_token = True

    if quote is not None:
        raise ValueError("unclosed quote")
    if in_token:
        tokens.append(current)
    return tokens


def parse_option(token, name):
    """'--name=value' 형식의 토큰에서 value 를 꺼낸다. 형식이 다르면 None."""
    prefix = f"--{name}="
    if not token.startswith(prefix):
        return None
    value = token[len(prefix):]
    return value if value else None


def format_commit(commit):
    """LOG 출력용 두 줄 문자열을 만든다."""
    stamp = commit.timestamp.strftime("%Y-%m-%d %H:%M:%S")
    return f"commit {commit.hash} ({commit.author}, {stamp}) [{commit.branch}]\n{commit.message}"


class MiniGitCLI:
    """명령어 이름을 실행 함수에 연결하고, 저장소 상태를 들고 있는 REPL."""

    def __init__(self):
        self.repo = None
        self.commands = {
            "init": self.cmd_init,
            "user": self.cmd_user,
            "branch": self.cmd_branch,
            "switch": self.cmd_switch,
            "commit": self.cmd_commit,
            "log": self.cmd_log,
            "path": self.cmd_path,
            "ancestors": self.cmd_ancestors,
            "search": self.cmd_search,
            "merge": self.cmd_merge,
            "diff": self.cmd_diff,
            "bench": self.cmd_bench,
            "help": self.cmd_help,
        }
        # 저장소가 없어도 실행할 수 있는 명령
        self.no_repo_needed = {"init", "diff", "bench", "help"}

    # ----- REPL -----

    def run(self):
        """프롬프트를 반복 출력하며 명령을 읽고 실행한다. exit/quit 로 끝난다."""
        while True:
            try:
                line = input(PROMPT)
            except (EOFError, KeyboardInterrupt):
                print()
                break

            if line.strip().lower() in ("exit", "quit"):
                break
            output = self.execute(line)
            if output:
                print(output)
                print()

    def execute(self, line):
        """입력 한 줄을 실행하고 출력할 문자열을 돌려준다. 오류도 문자열로 돌려준다."""
        try:
            tokens = tokenize(line)
        except ValueError:
            return INVALID_ARGS
        if not tokens:
            return ""

        name = tokens[0].lower()  # 명령어는 대소문자를 구분하지 않는다
        args = tokens[1:]

        if name not in self.commands:
            return f"Unknown command: {tokens[0]}"
        if self.repo is None and name not in self.no_repo_needed:
            return "Not initialized. Run: INIT <user_name>"

        try:
            return self.commands[name](args)
        except MiniGitError as error:
            return str(error)

    # ----- 저장소 및 브랜치 관리 -----

    def cmd_init(self, args):
        """INIT <user_name>: 저장소를 새로 만들고 main 브랜치, HEAD, 사용자를 설정한다."""
        if len(args) != 1 or not args[0].strip():
            return INVALID_ARGS
        self.repo = Repository(args[0])
        return (
            "Initialized repository.\n"
            f"Current branch: {self.repo.head}\n"
            f"Current user: {self.repo.author}"
        )

    def cmd_user(self, args):
        """USER <name>: 저장소는 그대로 두고 현재 사용자만 바꾼다. (추가 명령)"""
        if len(args) != 1 or not args[0].strip():
            return INVALID_ARGS
        self.repo.set_user(args[0])
        return f"Current user: {self.repo.author}"

    def cmd_branch(self, args):
        """BRANCH <branch_name>: 현재 커밋을 가리키는 새 브랜치를 만든다."""
        if len(args) != 1 or not args[0].strip():
            return INVALID_ARGS
        self.repo.create_branch(args[0])
        return f"Created branch: {args[0]}"

    def cmd_switch(self, args):
        """SWITCH <branch_name>: HEAD 를 다른 브랜치로 옮긴다."""
        if len(args) != 1:
            return INVALID_ARGS
        self.repo.switch(args[0])
        return f"Switched to branch: {args[0]}"

    def cmd_commit(self, args):
        """COMMIT <message>: 현재 HEAD 를 부모로 새 커밋을 만든다."""
        if len(args) != 1 or not args[0].strip():
            return INVALID_ARGS
        commit = self.repo.commit(args[0])
        return f"[{self.repo.head} {commit.hash}] {commit.message}"

    def cmd_merge(self, args):
        """MERGE <branch_name>: 부모가 2개인 merge 커밋을 만든다. (보너스)"""
        if len(args) != 1:
            return INVALID_ARGS
        commit = self.repo.merge(args[0])
        if commit is None:
            return "Already up to date."
        parents = ", ".join(commit.parents)
        return f"[{self.repo.head} {commit.hash}] {commit.message}\nParents: {parents}"

    # ----- 로그 및 탐색 -----

    def cmd_log(self, args):
        """LOG / LOG --sort-by=date|author"""
        if len(args) > 1:
            return INVALID_ARGS
        commits = self.repo.commits
        if not commits:
            return "No commits yet."

        if not args:
            # 부모가 항상 자식보다 먼저 나오는 순서 (위상 정렬)
            order = topological_order(commits, self.repo.children)
            ordered = [commits[h] for h in order]
        else:
            criterion = parse_option(args[0], "sort-by")
            all_commits = list(commits.values())
            if criterion == "date":
                # 동률(같은 초)은 먼저 만든 커밋이 먼저
                ordered = merge_sort(all_commits, key=lambda c: (c.timestamp, c.seq))
            elif criterion == "author":
                # 동률(같은 작성자)은 안정 정렬 덕분에 만든 순서가 유지된다
                ordered = merge_sort(all_commits, key=lambda c: c.author)
            else:
                return INVALID_ARGS

        return "\n".join(format_commit(c) for c in ordered)

    def cmd_path(self, args):
        """PATH <commit1> <commit2>: 두 커밋 사이의 최단 경로."""
        if len(args) != 2:
            return INVALID_ARGS
        start = self.repo.get_commit(args[0]).hash
        goal = self.repo.get_commit(args[1]).hash
        path = shortest_path(start, goal, self.repo.commits, self.repo.children)
        if path is None:
            return "No path"
        return "Path: " + " -> ".join(path)

    def cmd_ancestors(self, args):
        """ANCESTORS <commit_hash>: 도달 가능한 모든 조상 커밋."""
        if len(args) != 1:
            return INVALID_ARGS
        start = self.repo.get_commit(args[0]).hash
        ancestors = find_ancestors(start, self.repo.commits)
        if not ancestors:
            return "No ancestors"
        return self._format_list(f"Ancestors of {start}", ancestors)

    # ----- 검색 -----

    def cmd_search(self, args):
        """SEARCH <keyword> / SEARCH --author=<name> (역색인 기반)"""
        if len(args) != 1 or not args[0].strip():
            return INVALID_ARGS

        if args[0].startswith("--"):
            author = parse_option(args[0], "author")
            if author is None:
                return INVALID_ARGS
            hashes = self.repo.index.search_author(author)
        else:
            hashes = self.repo.index.search_keyword(args[0])

        if not hashes:
            return "Found 0 commits."
        return self._format_list("Found", hashes)

    def _format_list(self, title, hashes):
        """hash 목록을 '- hash: message' 줄들로 만든다."""
        count = len(hashes)
        noun = "commit" if count == 1 else "commits"
        if title == "Found":
            header = f"Found {count} {noun}:"
        else:
            header = f"{title} ({count} {noun}):"
        lines = [f"- {h}: {self.repo.commits[h].message}" for h in hashes]
        return header + "\n" + "\n".join(lines)

    # ----- 보너스 -----

    def cmd_diff(self, args):
        """DIFF <file1> <file2>: 두 텍스트 파일을 줄 단위로 비교한다."""
        if len(args) != 2:
            return INVALID_ARGS
        contents = []
        for path in args:
            try:
                contents.append(read_lines(path))
            except (OSError, UnicodeDecodeError):
                return f"File not found: {path}"

        result = diff_lines(contents[0], contents[1])
        if not result:
            return "(both files are empty)"
        return "\n".join(f"{mark} {text}" for mark, text in result)

    def cmd_bench(self, args):
        """BENCH: 병합 정렬과 삽입 정렬의 실행 시간을 입력 크기별로 비교한다."""
        if args:
            return INVALID_ARGS
        sizes = [500, 1000, 2000, 4000]
        generator = random.Random(42)  # 매번 같은 데이터로 비교하기 위한 고정 시드

        lines = [f"{'n':>6} | {'merge_sort (s)':>15} | {'insertion_sort (s)':>19}"]
        for size in sizes:
            data = [generator.randint(0, 1_000_000) for _ in range(size)]

            started = time.perf_counter()
            by_merge = merge_sort(data)
            merge_time = time.perf_counter() - started

            started = time.perf_counter()
            by_insertion = insertion_sort(data)
            insertion_time = time.perf_counter() - started

            check = "" if by_merge == by_insertion else "  (results differ!)"
            lines.append(f"{size:>6} | {merge_time:>15.5f} | {insertion_time:>19.5f}{check}")
        return "\n".join(lines)

    def cmd_help(self, args):
        """HELP: 명령어 목록."""
        return (
            "INIT <user_name>\n"
            "USER <name>\n"
            "BRANCH <branch_name>\n"
            "SWITCH <branch_name>\n"
            "COMMIT <message>\n"
            "MERGE <branch_name>\n"
            "LOG [--sort-by=date|author]\n"
            "PATH <commit1> <commit2>\n"
            "ANCESTORS <commit_hash>\n"
            "SEARCH <keyword> | SEARCH --author=<name>\n"
            "DIFF <file1> <file2>\n"
            "BENCH\n"
            "exit | quit"
        )


if __name__ == "__main__":
    MiniGitCLI().run()
