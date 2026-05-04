"""Unit tests for GitHub User Finder validation and API functions."""
import unittest
from unittest.mock import patch, MagicMock
import json
import urllib.error
from main import fetch_user, load_favorites, save_favorites


class TestGitHubUserFinder(unittest.TestCase):
    def test_load_favorites_file_not_exists(self):
        """load_favorites should return empty list if file doesn't exist."""
        with patch("os.path.exists", return_value=False):
            result = load_favorites()
            self.assertEqual(result, [])

    def test_load_favorites_invalid_json(self):
        """load_favorites should return empty list on JSON decode error."""
        mock_open = unittest.mock.mock_open(read_data="invalid json")
        with patch("os.path.exists", return_value=True), \
             patch("builtins.open", mock_open):
            result = load_favorites()
            self.assertEqual(result, [])

    def test_save_favorites(self):
        """save_favorites should write JSON to file."""
        favorites = [{"login": "test", "name": "Test User"}]
        mock_file = unittest.mock.mock_open()
        with patch("builtins.open", mock_file):
            save_favorites(favorites)
            mock_file.assert_called_once_with("favorites.json", "w", encoding="utf-8")
            handle = mock_file()
            written = handle.write.call_args[0][0]
            data = json.loads(written)
            self.assertEqual(data, favorites)

    @patch("urllib.request.urlopen")
    def test_fetch_user_success(self, mock_urlopen):
        """fetch_user should return parsed user data on success."""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "login": "octocat",
            "name": "The Octocat",
            "company": "GitHub",
            "location": "San Francisco",
            "public_repos": 10,
            "followers": 1000,
            "following": 50,
            "created_at": "2011-01-25T18:44:36Z",
            "html_url": "https://github.com/octocat",
            "avatar_url": "https://avatars.githubusercontent.com/u/583231?v=4",
        }).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        result = fetch_user("octocat")
        self.assertEqual(result["login"], "octocat")
        self.assertEqual(result["name"], "The Octocat")
        self.assertEqual(result["public_repos"], 10)
        self.assertEqual(result["followers"], 1000)

    @patch("urllib.request.urlopen")
    def test_fetch_user_not_found(self, mock_urlopen):
        """fetch_user should raise ValueError for 404."""
        mock_urlopen.side_effect = urllib.error.HTTPError(
            url="https://api.github.com/users/nonexistent",
            code=404,
            msg="Not Found",
            hdrs={},
            fp=None
        )
        with self.assertRaises(ValueError) as cm:
            fetch_user("nonexistent")
        self.assertIn("не найден", str(cm.exception))

    @patch("urllib.request.urlopen")
    def test_fetch_user_network_error(self, mock_urlopen):
        """fetch_user should raise ValueError on URLError."""
        mock_urlopen.side_effect = urllib.error.URLError("No connection")
        with self.assertRaises(ValueError) as cm:
            fetch_user("test")
        self.assertIn("Нет соединения", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
