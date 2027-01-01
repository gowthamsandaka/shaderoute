from datetime import date
from unittest.mock import MagicMock, patch

import pytest

from shaderoute.cli import _initialized, main
def test_cached_replay_remains_initialized_without_todays_forecast():
    metadata = '{"model_version":1,"configuration_fingerprint":"current"}'
    connection = MagicMock()
    connection.execute.return_value.fetchone.side_effect = [(2,), (date(2026, 5, 21),), (26,)]
    with patch("shaderoute.cli.Path.is_file", return_value=True), \
         patch("shaderoute.cli.Path.read_text", return_value=metadata), \
         patch("shaderoute.cli.configuration_fingerprint", return_value="current"), \
         patch("shaderoute.cli.load_routes", return_value={"routes": [{}]}), \
         patch("shaderoute.cli.connect") as connect:
        connect.return_value.__enter__.return_value = connection
        assert _initialized()
    assert "scenario='live'" not in str(connection.execute.call_args_list)


@pytest.mark.parametrize("initialized", [True, False])
def test_hosted_refresh_never_reinitializes_or_rebuilds_routes(initialized):
    with patch("sys.argv", ["shaderoute", "--refresh-only"]), \
         patch("shaderoute.cli._initialized", return_value=initialized), \
         patch("shaderoute.cli.refresh_live") as refresh, \
         patch("shaderoute.cli.initialize") as initialize:
        if initialized:
            main()
            refresh.assert_called_once_with()
        else:
            with pytest.raises(RuntimeError, match="matching model cache"):
                main()
            refresh.assert_not_called()
        initialize.assert_not_called()
