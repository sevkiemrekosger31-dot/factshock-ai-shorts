"""No live login, no real wait, no video upload."""
import json
import os
from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import Mock, patch

import cover_later as late


class CoverLater(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old = os.getcwd()
        os.chdir(self.tmp.name)
        self.addCleanup(os.chdir, self.old)
        self.youtube = Mock()
        self.send = self.youtube.thumbnails.return_value.set
        for ctx in (patch.object(late, 'client', return_value=self.youtube), patch('googleapiclient.http.MediaFileUpload')):
            ctx.start()
            self.addCleanup(ctx.stop)

    def test_new_video_gets_its_cover_twice_after_a_wait(self):
        late.FOLDER.mkdir()
        (late.FOLDER / 'ABCdef_1234.jpg').write_bytes(b'x')
        with patch('time.sleep') as wait:
            late.fresh()
        self.assertEqual([c.args[0] for c in wait.call_args_list], list(late.PAUSES))
        self.assertGreaterEqual(late.PAUSES[0], 240)
        self.assertEqual([c.kwargs['videoId'] for c in self.send.call_args_list], ['ABCdef_1234'] * 2)
        self.assertTrue((late.FOLDER / 'accepted').exists())
        self.youtube.videos.assert_not_called()

    def test_nothing_uploaded_nothing_set(self):
        with patch('time.sleep') as wait:
            late.fresh()
        wait.assert_not_called()
        self.send.assert_not_called()

    def test_older_videos_use_the_picture_of_their_own_run(self):
        late.LIST.write_text(json.dumps([dict(video='ABCdef_1234', run=7, artifact='a')]))

        def download(cmd, check):
            folder = Path(cmd[cmd.index('-D') + 1])
            folder.mkdir(parents=True)
            (folder / 'cover.jpg').write_bytes(b'x')
        with patch('subprocess.run', side_effect=download), patch.dict(os.environ, GITHUB_REPOSITORY='o/r'):
            late.again()
            self.send.assert_called_once()
            self.send.return_value.execute.side_effect = OSError()
            with patch('subprocess.run'), self.assertRaises(SystemExit):
                late.again()
        self.youtube.videos.assert_not_called()
