//! A long prefill: an engine reading a long prompt streams no token for minutes
//! and sends SSE comments (`: keepalive`) meanwhile.  The backend reports each
//! comment as work, an empty piece, as it does a reasoning event, so the agent
//! sends the hub its alive chunk and the hub's stall timer does not take the
//! node for dead.  A mock engine streams the comments before its answer.

use std::net::SocketAddr;

use axum::{http::header, response::IntoResponse, routing::post, Router};
use serde_json::{json, Value};

use exnode::backend::{Backend, BackendKind, ChatJob};

/// Three keepalive comments while the prompt is read, then a one-token answer
/// and the usage.
const PREFILL_THEN_ANSWER: &str = concat!(
    ": keepalive\n\n",
    ": keepalive\n\n",
    ": keepalive\n\n",
    "data: {\"choices\":[{\"index\":0,\"delta\":{\"content\":\"ready\"},\"finish_reason\":null}]}\n\n",
    "data: {\"choices\":[{\"index\":0,\"delta\":{},\"finish_reason\":\"stop\"}],",
    "\"usage\":{\"prompt_tokens\":200000,\"completion_tokens\":1}}\n\n",
    "data: [DONE]\n\n",
);

async fn mock_engine() -> SocketAddr {
    async fn chat() -> impl IntoResponse {
        ([(header::CONTENT_TYPE, "text/event-stream")], PREFILL_THEN_ANSWER)
    }
    let app = Router::new().route("/v1/chat/completions", post(chat));
    let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
    let addr = listener.local_addr().unwrap();
    tokio::spawn(async move { axum::serve(listener, app).await.unwrap() });
    addr
}

fn job<'a>(messages: &'a [Value], params: &'a Value) -> ChatJob<'a> {
    ChatJob { model: "m", messages, params, tools: None, max_tokens: 16, window: 262_080 }
}

#[tokio::test]
async fn a_long_prefill_streams_keepalives_and_the_node_reports_each_as_work() {
    let backend = Backend::new(BackendKind::OpenAi, &format!("http://{}", mock_engine().await), None);
    let (messages, params) = (vec![json!({"role": "user", "content": "hi"})], json!({}));
    let mut pieces: Vec<String> = Vec::new();
    let gen = backend
        .chat_stream(&job(&messages, &params), |piece| {
            pieces.push(piece.to_string());
            true
        })
        .await
        .unwrap();
    // one empty piece per comment, before the answer's text
    assert_eq!(pieces, ["", "", "", "ready"]);
    assert!(!gen.cancelled);
    assert_eq!((gen.prompt_tokens, gen.output_tokens), (200_000, 1));
}

#[tokio::test]
async fn a_job_cancelled_while_the_prompt_is_read_stops_at_the_next_keepalive() {
    let backend = Backend::new(BackendKind::OpenAi, &format!("http://{}", mock_engine().await), None);
    let (messages, params) = (vec![json!({"role": "user", "content": "hi"})], json!({}));
    let mut seen: Vec<String> = Vec::new();
    let gen = backend
        .chat_stream(&job(&messages, &params), |piece| {
            seen.push(piece.to_string());
            false
        })
        .await
        .unwrap();
    // the caller said stop at the first keepalive, before any answer was streamed
    assert_eq!(seen, [""]);
    assert!(gen.cancelled);
}
