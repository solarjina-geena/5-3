"""커밋 그래프 탐색 알고리즘.

그래프 전용 라이브러리 없이 dict, list, set만으로 구현한다.

공통 입력
- commits : dict, 커밋 hash -> Commit (Commit.parents 는 부모 hash 목록)
- children: dict, 부모 hash -> 자식 hash 목록
"""


def topological_order(commits, children):
    """부모가 항상 자식보다 먼저 나오는 순서로 커밋 hash 목록을 돌려준다.

    칸(Kahn) 알고리즘:
    1. 커밋마다 '아직 출력되지 않은 부모 수'를 센다.
    2. 그 값이 0인 커밋(최초 커밋)을 대기열에 넣는다.
    3. 대기열에서 하나 꺼내 출력하고, 그 자식들의 값을 1씩 줄인다.
    4. 값이 0이 된 자식을 대기열에 넣는다.

    시간복잡도: O(V + E) (V = 커밋 수, E = 부모 연결 수)
    """
    remaining_parents = {}
    for commit_hash, commit in commits.items():
        remaining_parents[commit_hash] = len(commit.parents)

    # commits 는 생성 순서대로 들어 있으므로 대기열 순서가 실행마다 같다.
    queue = [h for h in commits if remaining_parents[h] == 0]
    front = 0
    order = []

    while front < len(queue):
        current = queue[front]
        front += 1
        order.append(current)
        for child in children.get(current, []):
            remaining_parents[child] -= 1
            if remaining_parents[child] == 0:
                queue.append(child)

    return order


def find_ancestors(start, commits):
    """start 커밋에서 부모 방향으로 도달할 수 있는 모든 조상 hash 목록을 돌려준다.

    BFS로 가까운 조상부터 모은다. 방문 기록(set)이 있어서,
    merge 커밋 때문에 같은 조상에 두 갈래로 도달해도 한 번만 담긴다.
    start 자신은 결과에 넣지 않는다.

    시간복잡도: O(V + E)
    """
    visited = set()
    result = []
    queue = list(commits[start].parents)
    front = 0

    while front < len(queue):
        current = queue[front]
        front += 1
        if current in visited:
            continue
        visited.add(current)
        result.append(current)
        for parent in commits[current].parents:
            if parent not in visited:
                queue.append(parent)

    return result


def shortest_path(start, goal, commits, children):
    """두 커밋 사이의 최단 경로(hash 목록)를 돌려준다. 경로가 없으면 None.

    부모-자식 연결을 방향 없는 간선으로 보고, 간선 수가 가장 적은 경로를 찾는다.
    최단 경로가 여러 개면 'h1->h2->...' 문자열이 사전순으로 가장 작은 경로를 고른다.

    방법
    1. 도착 커밋에서 BFS를 돌려 모든 커밋의 '도착점까지 거리'를 구한다.
    2. 출발 커밋에 거리 값이 없으면 연결되어 있지 않은 것이다.
    3. 출발 커밋에서 시작해, 이웃 중 거리가 정확히 1 줄어드는 커밋만 후보로 삼고
       그중 hash가 가장 작은 것으로 이동한다. (hash 길이가 모두 같아야 성립한다)

    시간복잡도: O(V + E)
    """

    def neighbors(commit_hash):
        return list(commits[commit_hash].parents) + children.get(commit_hash, [])

    distance = {goal: 0}
    queue = [goal]
    front = 0
    while front < len(queue):
        current = queue[front]
        front += 1
        for nxt in neighbors(current):
            if nxt not in distance:
                distance[nxt] = distance[current] + 1
                queue.append(nxt)

    if start not in distance:
        return None

    path = [start]
    current = start
    while current != goal:
        best = None
        for nxt in neighbors(current):
            if distance[nxt] == distance[current] - 1:
                if best is None or nxt < best:
                    best = nxt
        path.append(best)
        current = best
    return path
