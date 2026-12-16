import unittest
from unittest.mock import patch
import urllib.error
import urllib.request
import refresh_media as media

IMAGE = 'https://cdn4.telesco.pe/file/one.jpg'
OLD = 'https://cdn4.telesco.pe/file/expired.jpg'
VIDEO = 'https://video.cdninstagram.com/clip.mp4'


class Response:
    status = 200
    headers = {'Content-Type': 'image/jpeg'}
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass


class MediaTests(unittest.TestCase):
    def test_exact_telegram_message_only(self):
        parser = media.SourceParser(('telegram', 'channel', '42'))
        parser.feed('''<div data-post="channel/41"><a class="tgme_widget_message_photo_wrap"
          style="background-image:url('https://cdn4.telesco.pe/wrong.jpg')"></a></div>
          <div data-post="CHANNEL/42"><div><a class="tgme_widget_message_photo_wrap"
          style="background-image:url('https://cdn4.telesco.pe/file/one.jpg')"></a></div></div>
          <div data-post="channel/43"><video src="https://cdn4.telesco.pe/wrong.mp4"></video></div>''')
        self.assertEqual(parser.media(), ([IMAGE], [], True))

    def test_missing_telegram_post_never_uses_neighbor(self):
        parser = media.SourceParser(('telegram', 'channel', '42'))
        parser.feed('<div data-post="channel/43"><video src="' + VIDEO + '"></video></div>')
        self.assertEqual(parser.media(), ([], [], False))

    def test_telegram_avatar_requires_matching_channel_action(self):
        for domain, expected in [('Different', False), ('CHANNEL', True)]:
            parser = media.SourceParser(('telegram', 'channel'))
            parser.feed('<meta property="og:image" content="' + IMAGE + '"><a class="tgme_action_button_new" href="tg://resolve?domain=' + domain + '">View</a>')
            self.assertEqual(parser.media(), ([IMAGE] if expected else [], [], expected))

    def test_instagram_login_and_wrong_shortcode_are_rejected(self):
        for canonical in ('https://www.instagram.com/', 'https://www.instagram.com/p/ABC/'):
            parser = media.SourceParser(('instagram', 'AbC'))
            parser.feed('<meta property="og:url" content="' + canonical + '"><meta property="og:image" content="' + IMAGE + '">')
            self.assertEqual(parser.media(), ([], [], False))
        parser = media.SourceParser(('instagram', 'AbC'))
        parser.feed('<link rel="canonical" href="https://www.instagram.com/reel/AbC/"><meta property="og:image" content="' + IMAGE + '">')
        self.assertEqual(parser.media(), ([IMAGE], [], True))

    def test_redirect_host_validation(self):
        for url in ('https://cdninstagram.com.attacker.test/a', 'http://cdn4.telesco.pe/a',
                    'https://127.0.0.1/a', 'https://cdn4.telesco.pe:8443/a',
                    'https://secret@cdn4.telesco.pe/a'):
            self.assertFalse(media.allowed(url), url)
            with self.assertRaises(ValueError):
                media.SafeRedirect('media').redirect_request(urllib.request.Request(IMAGE), None, 302, '', {}, url)

    def test_head_405_uses_bounded_range_request(self):
        error = urllib.error.HTTPError(IMAGE, 405, 'Method not allowed', {}, None)
        with patch.object(media, 'request', side_effect=[error, Response()]) as req:
            self.assertEqual(media.probe(IMAGE), 'healthy')
            self.assertEqual(req.call_args.kwargs, {'headers': {'Range': 'bytes=0-0'}})

    def test_login_html_is_not_healthy_media(self):
        response = Response()
        response.headers = {'Content-Type': 'text/html'}
        with patch.object(media, 'request', return_value=response):
            self.assertEqual(media.probe(IMAGE), 'unknown')

    def test_failed_recovery_preserves_original_urls(self):
        case = dict(id='case', source_url='https://t.me/channel/42', image_urls=[OLD], video_urls=[VIDEO])
        with patch.object(media, 'probe', return_value='blocked'), patch.object(media, 'recover', return_value=([], [], 'blocked')):
            payload, report = media.build_updates([], [case])
        updated = payload['p_integrations'][0]
        self.assertEqual(updated['image_urls'], [OLD])
        self.assertEqual(updated['video_urls'], [VIDEO])
        self.assertEqual(report['refreshed_records'], 0)

    def test_verified_replacement_keeps_working_gallery_and_cas_values(self):
        case = dict(id='case', source_url='https://t.me/channel/42', image_urls=[OLD, IMAGE], video_urls=[VIDEO])
        new = 'https://cdn4.telesco.pe/new.jpg'
        with patch.object(media, 'probe', side_effect=lambda u: 'expired' if u == OLD else 'healthy'), patch.object(media, 'recover', return_value=([new], [], 'matched')):
            payload, report = media.build_updates([], [case])
        updated = payload['p_integrations'][0]
        self.assertEqual(updated['image_urls'], [IMAGE, new])
        self.assertEqual(updated['old_images'], [OLD, IMAGE])
        self.assertEqual(updated['video_urls'], [VIDEO])
        self.assertEqual(report['refreshed_records'], 1)

    def test_rate_limit_stops_other_source_requests(self):
        cases = [dict(id=str(n), source_url='https://www.instagram.com/p/Code' + str(n) + '/', image_urls=[OLD], video_urls=[]) for n in range(3)]
        with patch.object(media, 'probe', return_value='expired'), patch.object(media, 'recover', return_value=([], [], 'rate_limited')) as recover:
            payload, _ = media.build_updates([], cases)
        self.assertEqual(recover.call_count, 1)
        self.assertEqual(payload['p_integrations'][-1]['health']['source'], 'deferred')


if __name__ == '__main__':
    unittest.main()
