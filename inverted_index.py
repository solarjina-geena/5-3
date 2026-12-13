"""역색인(Inverted Index).

'커밋 -> 단어들'이 아니라 '단어 -> 그 단어가 들어 있는 커밋들'을 저장한다.
검색할 때 모든 커밋을 훑지 않고 dict에서 바로 후보를 꺼낸다.
"""


class InvertedIndex:
    """키워드 색인과 작성자 색인을 함께 관리한다.

    - keyword_index: 소문자 단어 -> 커밋 hash 목록
    - author_index : 작성자 이름 -> 커밋 hash 목록

    hash 목록은 커밋이 추가된 순서(생성 순서)를 그대로 유지한다.
    """

    def __init__(self):
        self.keyword_index = {}
        self.author_index = {}

    @staticmethod
    def tokenize(text):
        """문자열을 공백 기준으로 나누고 소문자로 바꾼 토큰 목록을 돌려준다."""
        return text.lower().split()

    def add(self, commit):
        """커밋 하나를 두 색인에 등록한다. 비용은 메시지의 단어 수에 비례한다."""
        seen = set()
        for token in self.tokenize(commit.message):
            if token in seen:  # 같은 메시지에 같은 단어가 두 번 나와도 한 번만 등록
                continue
            seen.add(token)
            self.keyword_index.setdefault(token, []).append(commit.hash)

        self.author_index.setdefault(commit.author, []).append(commit.hash)

    def search_keyword(self, query):
        """키워드로 커밋 hash 목록을 찾는다.

        단어가 하나면 dict 조회 한 번(평균 O(1))으로 끝난다.
        단어가 여러 개면 각 단어의 결과에 모두 들어 있는 커밋만 남긴다(교집합).
        """
        tokens = self.tokenize(query)
        if not tokens:
            return []

        result = list(self.keyword_index.get(tokens[0], []))
        for token in tokens[1:]:
            other = set(self.keyword_index.get(token, []))
            result = [h for h in result if h in other]
        return result

    def search_author(self, name):
        """작성자 이름으로 커밋 hash 목록을 찾는다. 대소문자를 구분한다."""
        return list(self.author_index.get(name, []))
