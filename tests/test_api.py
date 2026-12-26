import pytest
from conftest import sign_in


def test_login_refresh_and_profile(client):
    tokens = sign_in(client)
    profile = client.get("users/me").json()
    assert profile["id"] == 1 and "password_hash" not in profile
    assert client.put("users/me", json={"name": "Ann"}).json()["name"] == "Ann"
    assert (
        client.post(
            "auth/refresh", json={"refresh_token": tokens["refresh_token"]}
        ).status_code
        == 200
    )
    assert (
        client.post(
            "auth/refresh", json={"refresh_token": tokens["access_token"]}
        ).status_code
        == 401
    )


def test_unauthorized(client):
    assert client.get("tasks").status_code == 401


def test_project(owner):
    assert owner.get("projects").json()["total"] == 1
    assert owner.put("projects/1", json={"name": "New"}).status_code == 200
    assert owner.delete("projects/1").status_code == 204


def test_forbidden(board):
    sign_in(board, "other@example.org")
    assert board.get("tasks/1").status_code == 403
    assert board.get("projects").json()["total"] == 0


def test_crud(board):
    assert board.get("tasks/1").json()["title"] == "Test"
    assert (
        board.put("tasks/1", json={"title": "A", "status": "done"}).json()["status"]
        == "done"
    )
    assert board.delete("tasks/1").status_code == 204
    assert board.get("tasks/1").status_code == 404


def test_validation(owner):
    assert owner.post("projects/1/tasks", json={"title": " "}).status_code == 422
    assert owner.get("tasks?size=0").status_code == 422


def test_filter(board):
    board.post("projects/1/tasks", json={"title": "A"})
    assert board.get("tasks?tag=api&status=todo&project_id=1").json()["total"] == 1
    page = board.get("tasks?sort_by=title&size=1&page=2").json()
    assert page["pages"] == 2 and page["items"][0]["title"] == "Test"


def test_comments(board):
    assert board.post("tasks/1/comments", json={"text": "OK"}).status_code == 201
    assert board.get("tasks/1/comments").json()["items"][0]["text"] == "OK"


def test_file(board):
    assert (
        board.post(
            "tasks/1/attachments", files={"file": ("a.txt", b"OK", "text/plain")}
        ).status_code
        == 201
    )
    assert board.get("attachments/1").content == b"OK"
    assert board.delete("attachments/1").status_code == 204


@pytest.mark.parametrize(
    "name,size,status", [("a.exe", 1, 415), ("a.txt", 5242881, 413)]
)
def test_bad_files(board, name, size, status):
    assert (
        board.post(
            "tasks/1/attachments", files={"file": (name, b"x" * size, "text/plain")}
        ).status_code
        == status
    )


def test_error_contract(client):
    assert client.get("tasks").json()["error"]["code"] == "unauthorized"


def test_cascade(board, tmp_path):
    board.post("tasks/1/attachments", files={"file": ("a.txt", b"OK", "text/plain")})
    assert board.delete("projects/1").status_code == 204
    assert not list((tmp_path / "uploads").iterdir())
    assert board.get("attachments/1").status_code == 404
