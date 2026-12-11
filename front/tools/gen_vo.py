import asyncio, json, sys, os
import edge_tts
from mutagen.mp3 import MP3
out_dir, json_path = sys.argv[1], sys.argv[2]
LINES = [
 ("s01", "맛집 링크, 팝업 일정, 신청 마감. 일단 카카오톡 나와의 채팅에 보내 둡니다. 그리고, 잊어버립니다."),
 ("s02", "카카오톡은 국내 이용률 1위 메신저입니다. 하지만 한 연구에서, 저장해 둔 북마크를 다시 찾아 쓴 비율은 16퍼센트에 그쳤습니다. 팝업스토어는 평균 15.7일이면 끝납니다. 2주만 잊어도, 기회는 사라집니다."),
 ("s03", "나챗방 서랍 비서. 나에게 보내 두고 잊은 것을, 놓치기 전에 일정과 지도로 꺼내 드립니다."),
 ("s04", "구조는 단순합니다. 사용자가 대화 내보내기 파일을 넣으면, 빌더 에이전트가 우리 서버의 도구 여섯 개를 불러 씁니다. 장소는 카카오 로컬 API로 찾고, 링크 본문은 외부 조회 API로 읽어 옵니다."),
 ("s05", "첫 단계는 읽기입니다. 내보내기 텍스트를 한 줄씩 읽어, 저장 날짜가 붙은 메모 마흔 건으로 바꿉니다. 파일에 적힌 저장 날짜가, 모든 계산의 기준일이 됩니다."),
 ("s06", "다음은 나누기입니다. AI는 문장에서 가게 이름과 날짜 표현만 찾아냅니다. 분류와 날짜 계산은 서버의 코드가 합니다. 마흔 건은, 장소 여덟 곳, 일정 스무 건, 기타 열한 건으로 나뉩니다."),
 ("s07", "애매한 것은 억지로 확정하지 않습니다. 12월 6일 토요일이라고 적었지만, 달력으로는 일요일입니다. 24일 아니면 25일, 월말, 내년 3월. 이런 메모는 이유와 함께, 확인 필요로 따로 보여 드립니다."),
 ("s08", "그래서 나오는 것이, 잊은 것 점검표입니다. 이미 지난 일정 열세 건. 7일 안에 끝나는 일정 두 건. 3주 넘게 잊고 있던 장소 네 곳. 확인이 필요한 메모 일곱 건. 가장 급한 것부터 보여 드립니다."),
 ("s09", "두 달 넘게 묵혀 둔 베이글 가게와 카페도 다시 꺼냅니다. 그리고 돌아오는 토요일 오전 11시에, 다시 보기 일정을 잡아 드립니다."),
 ("s10", "마지막은 돌려주기입니다. 마감 일정과 다시 보기 일정, 모두 여섯 건을, 전날 오전 9시 알림이 들어간 캘린더 파일과 구글 캘린더 링크로 만들어 드립니다. 장소는 카카오맵 링크로 연결됩니다."),
 ("s11", "같은 입력에는 같은 결과가 나와야 합니다. 날짜와 분류를 코드가 계산하기 때문에, 열다섯 번의 반복 실행에서 열다섯 번 모두 정답과 일치했습니다. 자동 테스트 서른세 개도 모두 통과합니다."),
 ("s12", "안전도 설계에 넣었습니다. 여섯 개 도구는 모두 읽기 전용으로 표시했고, 내부 주소로 향하는 링크는 차단합니다. 지도 링크는 본문을 긁지 않고, 장소는 공식 카카오 로컬 API로만 찾습니다."),
 ("s13", "샘플로 해보기, 한마디면 됩니다. 로그인 없이, 한 번의 응답으로. 나챗방 서랍 비서였습니다."),
]
async def main():
    res = {}
    for key, text in LINES:
        p = os.path.join(out_dir, key + ".mp3")
        for attempt in range(4):
            try:
                cues=[]
                com=edge_tts.Communicate(text, "ko-KR-SunHiNeural", rate="+4%", boundary="SentenceBoundary")
                with open(p,"wb") as f:
                    async for ch in com.stream():
                        if ch["type"]=="audio": f.write(ch["data"])
                        elif ch["type"] in ("SentenceBoundary","WordBoundary"):
                            cues.append({"t": round(ch["offset"]/1e7,3), "d": round(ch["duration"]/1e7,3), "text": ch["text"]})
                break
            except Exception as e:
                print("retry", key, repr(e)); await asyncio.sleep(3)
        res[key] = {"sec": round(MP3(p).info.length, 3), "text": text, "cues": cues}
    json.dump(res, open(json_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print({k: v["sec"] for k, v in res.items()}, round(sum(v["sec"] for v in res.values()), 1))
asyncio.run(main())
