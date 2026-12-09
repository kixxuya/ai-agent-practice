import React from 'react';

export default function EvidencePanel({ sources, mode }) {
  const candidates = Array.isArray(sources)
    ? sources.filter((item) => item && typeof item === 'object')
    : [];

  return (
    <section
      aria-labelledby="evidence-heading"
      style={{
        marginTop: 24,
        padding: 20,
        background: '#fff',
        border: '1px solid #ddd6fe',
        borderRadius: 12
      }}
    >
      <h2 id="evidence-heading" style={{ color: '#6d28d9', marginTop: 0 }}>
        검색 후보 근거
      </h2>

      {candidates.length === 0 ? (
        <p>
          {mode === 'MOCK'
            ? 'MOCK 모드에서는 검색을 수행하지 않아 후보가 없습니다.'
            : '반환된 검색 후보가 없습니다.'}
        </p>
      ) : (
        <>
          <p>
            검색된 후보 {candidates.length}개입니다.
            답변에서 인용한 출처와 원문을 함께 확인하세요.
          </p>

          <ol style={{ paddingLeft: 24 }}>
            {candidates.map((item, index) => (
              <li
                key={`${item.id ?? 'candidate'}-${index}`}
                style={{
                  marginBottom: 16,
                  padding: 12,
                  background: '#f5f3ff',
                  borderRadius: 8
                }}
              >
                <strong>{item.source || '파일명 정보 없음'}</strong>

                <div style={{ marginTop: 8 }}>
                  페이지: {item.page ?? '정보 없음'}
                </div>

                <div>
                  유사도: {
                    typeof item.similarity === 'number'
                    && Number.isFinite(item.similarity)
                      ? item.similarity.toFixed(3)
                      : '정보 없음'
                  }
                </div>

                <details style={{ marginTop: 8 }}>
                  <summary>청크 ID 보기</summary>
                  <code style={{ overflowWrap: 'anywhere' }}>
                    {item.id || '정보 없음'}
                  </code>
                </details>
              </li>
            ))}
          </ol>

          <small>
            유사도는 답변 정확도를 나타내는 확률이 아닙니다.
          </small>
        </>
      )}
    </section>
  );
}
