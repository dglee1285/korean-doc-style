"""실행: python -m unittest discover tests"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from check_style import COLLOQUIAL, NARRATIVE, SPACING, SYMBOL, check_text  # noqa: E402


def categories(text):
    return {category for _, category, _ in check_text(text)}


class Detected(unittest.TestCase):
    def check(self, category, samples):
        for sample in samples:
            with self.subTest(sample):
                self.assertIn(category, categories(sample))

    def test_narrative(self):
        self.check(NARRATIVE, [
            "두 서버의 사양과 실행 방식이다.",
            "컨테이너를 자동으로 기동합니다.",
            "- 배치 작업을 실행한다",
            "| 배포 | 자동으로 실행된다 |",
            "**설정을 변경한다.**",
            "작업이 끝났다. 이후 결과 확인",
        ])

    def test_colloquial(self):
        self.check(COLLOQUIAL, [
            "매일 새벽 배치가 돈다.",
            "외부 API를 부른다.",
            "인증 서버가 맡는 역할",
            "캐시를 쓰는 구조",
            "로그를 본다.",
            "이미지를 올린 뒤 배포",
            "서버를 켜고 확인",
            "모델을 고르는 기준",
            "저장 버튼을 누르면 완료",
            "요청이 들어오면 처리",
            "확인 단추 선택",
        ])

    def test_spacing(self):
        self.check(SPACING, [
            "DB 가 중지된 경우",
            "전체의 90% 를 처리",
            "관리 서버(운영) 에서 실행",
            "`config.yml` 의 설정값",
            "**API** 는 별도 제공",
            "1) API 를 호출",
        ])

    def test_symbol(self):
        self.check(SYMBOL, list("—–·ㆍ→「※①×…✅"))


class Passed(unittest.TestCase):
    def test_clean(self):
        for sample in [
            "서버 기동 시 컨테이너 자동 기동",
            "API의 응답 시간 90%를 1초 이내로 유지",
            "`config.yml`의 설정값 변경",
            "요청 수신 > 인증 > 처리",
            "이전 버전보다",
            "보고서 작성 및 결과 보고",
            "읽기, 쓰기 권한",
            "조사는 붙여 씀",
            "1) 이 기능의 사용 조건",
            "- [x] 이 항목 완료",
            "3 x 4 배열",
        ]:
            with self.subTest(sample):
                self.assertEqual(check_text(sample), [])

    def test_quoted_screen_text(self):
        self.assertEqual(check_text("저장 시 '등록이 완료되었습니다.' 표시"), [])
        self.assertEqual(check_text('"저장 버튼을 누르세요 → 완료" 문구 표시'), [])

    def test_code_and_url(self):
        self.assertEqual(check_text("```\n로그를 본다. →\n```\n결과 확인"), [])
        self.assertEqual(check_text("`A → B` 형식"), [])
        self.assertEqual(check_text("https://example.com/a·b 참고"), [])

    def test_check_resumes_after_code_block(self):
        self.assertEqual(
            check_text("```\ncode\n```\n로그 → 저장"), [(4, SYMBOL, "→")]
        )

    def test_readme(self):
        self.assertEqual(check_text((ROOT / "README.md").read_text("utf-8")), [])


if __name__ == "__main__":
    unittest.main()
