import unittest
from subtitle_check import inspect_subtitle, compare_subtitles, read_cues


def srt(offset=0, drift=False):
    def time(t):
        return f'00:{int(t) // 60:02d}:{int(t) % 60:02d},{round(t % 1 * 1000):03d}'
    return '\n\n'.join(f'{i + 1}\n{time(i * 10 + offset + (i if drift else 0))} --> '
                       f'{time(i * 10 + offset + (i if drift else 0) + 2)}\n'
                       f'这是中文字幕\nThe speaker says word{chr(97 + i)} here.' for i in range(18)).encode()


class SubtitleCheckTests(unittest.TestCase):
    def test_utf16_and_utf8_have_identical_cues(self):
        data = srt()
        self.assertEqual(read_cues(data), read_cues(data.decode().encode('utf-16')))

    def test_reports_beginning_middle_end_without_claiming_video_sync(self):
        result = compare_subtitles(srt(6.45), srt())
        self.assertEqual(result['matched_dialogue'], 18)
        self.assertTrue(result['sufficient_matches'])
        self.assertEqual([b['median_seconds'] for b in result['bands']], [6.45] * 3)
        self.assertFalse(result['video_sync_verified'])

    def test_segment_changes_are_not_flattened_into_one_offset(self):
        result = compare_subtitles(srt(2, drift=True), srt())
        self.assertEqual(len({b['median_seconds'] for b in result['bands']}), 3)

    def test_repeated_short_dialogue_is_not_enough_to_establish_match(self):
        repeated = srt().decode()
        import re
        repeated = re.sub(r'word[a-z]', 'same', repeated).encode()
        self.assertFalse(compare_subtitles(repeated, repeated)['sufficient_matches'])

    def test_non_subtitles_and_reversed_timestamps_fail(self):
        for data in [b'<html>please log in</html>', b'1\n00:00:02,000 --> 00:00:01,000\nhello']:
            with self.assertRaises(ValueError):
                inspect_subtitle(data)


if __name__ == '__main__':
    unittest.main()
