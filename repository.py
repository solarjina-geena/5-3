"""커밋과 저장소(커밋 그래프, 브랜치, HEAD, 사용자)를 담는 모듈."""

import hashlib
from datetime import datetime

from graph_algorithms import find_ancestors
from inverted_index import InvertedIndex


class MiniGitError(Exception):
    """사용자에게 그대로 보여 줄 오류 메시지를 담는 예외."""


class Commit:
    """커밋 그래프의 노드 하나.

    필수 필드: hash, message, author, timestamp, parents
    추가 필드: seq(생성 순번, 동률 처리용), branch(만들어진 브랜치 이름, 출력용)
    """

    def __init__(self, commit_hash, message, author, timestamp, parents, seq, branch):
        self.hash = commit_hash
        self.message = message
        self.author = author
        self.timestamp = timestamp
        self.parents = parents  # 부모 커밋 hash 목록 (0개, 1개, merge 는 2개)
        self.seq = seq
        self.branch = branch


class Repository:
    """메모리 안에서만 동작하는 Mini Git 저장소.

    - commits : hash -> Commit (hash 로 O(1) 조회)
    - children: 부모 hash -> 자식 hash 목록 (위상 정렬, PATH 에서 사용)
    - branches: 브랜치 이름 -> 최신 커밋 hash (커밋이 없으면 None)
    - head    : 현재 브랜치 이름 (커밋 hash 가 아니다)
    - author  : 현재 사용자
    - index   : 역색인 (keyword / author)

    커밋의 부모는 이미 존재하는 커밋 중에서만 고르고 만든 뒤에는 바꾸지 않으므로,
    간선은 항상 나중 커밋 -> 먼저 커밋 방향이다. 그래서 순환이 생길 수 없다(DAG).
    """

    HASH_LENGTH = 7

    def __init__(self, user_name):
        self.commits = {}
        self.children = {}
        self.branches = {"main": None}
        self.head = "main"
        self.author = user_name
        self.index = InvertedIndex()
        self.seq = 0

    # ----- 내부 도구 -----

    def _new_hash(self, message, timestamp):
        """세션 안에서 겹치지 않는 고정 길이(7자리) hash 를 만든다.

        순번, 메시지, 작성자, 시각을 sha1 에 넣고 앞 7자리를 쓴다.
        앞 7자리만 쓰면 드물게 겹칠 수 있으므로, 이미 있는 값이면 다시 만든다.
        """
        attempt = 0
        while True:
            source = f"{self.seq}|{attempt}|{message}|{self.author}|{timestamp.isoformat()}"
            candidate = hashlib.sha1(source.encode("utf-8")).hexdigest()[: self.HASH_LENGTH]
            if candidate not in self.commits:
                return candidate
            attempt += 1

    def _create_commit(self, message, parents):
        """커밋을 만들어 그래프와 역색인에 등록하고, 현재 브랜치만 새 커밋으로 옮긴다."""
        self.seq += 1
        timestamp = datetime.now().replace(microsecond=0)
        commit_hash = self._new_hash(message, timestamp)
        commit = Commit(commit_hash, message, self.author, timestamp, parents, self.seq, self.head)

        self.commits[commit_hash] = commit
        for parent in parents:
            self.children.setdefault(parent, []).append(commit_hash)
        self.index.add(commit)
        self.branches[self.head] = commit_hash
        return commit

    # ----- 명령 -----

    def set_user(self, user_name):
        """저장소는 그대로 두고 현재 사용자만 바꾼다. (추가 명령 USER)"""
        self.author = user_name

    def create_branch(self, name):
        """현재 커밋(HEAD)을 가리키는 새 브랜치를 만든다."""
        if name in self.branches:
            raise MiniGitError(f"Branch already exists: {name}")
        self.branches[name] = self.branches[self.head]

    def switch(self, name):
        """HEAD 를 지정한 브랜치로 옮긴다."""
        if name not in self.branches:
            raise MiniGitError(f"Unknown branch: {name}")
        self.head = name

    def commit(self, message):
        """현재 HEAD 를 부모로 하는 새 커밋을 만든다. 최초 커밋은 부모가 없다."""
        parent = self.branches[self.head]
        parents = [] if parent is None else [parent]
        return self._create_commit(message, parents)

    def merge(self, name):
        """부모가 2개인 merge 커밋을 만든다. (보너스)

        부모 = [현재 브랜치의 최신 커밋, 대상 브랜치의 최신 커밋]
        파일 내용을 합치는 작업은 없고, 그래프에 합류 지점만 만든다.
        만들 필요가 없으면 None 을 돌려준다.
        """
        if name not in self.branches:
            raise MiniGitError(f"Unknown branch: {name}")
        if name == self.head:
            raise MiniGitError("Cannot merge a branch into itself")

        current = self.branches[self.head]
        target = self.branches[name]
        if current is None or target is None:
            raise MiniGitError("Nothing to merge")
        # 대상 브랜치의 커밋이 이미 현재 브랜치에 포함되어 있으면 합칠 것이 없다.
        if current == target or target in find_ancestors(current, self.commits):
            return None

        message = f"Merge branch '{name}' into {self.head}"
        return self._create_commit(message, [current, target])

    def get_commit(self, commit_hash):
        """hash 로 커밋을 찾는다. 없으면 표준 오류 메시지를 낸다."""
        if commit_hash not in self.commits:
            raise MiniGitError(f"Unknown commit: {commit_hash}")
        return self.commits[commit_hash]
