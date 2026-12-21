"""Use one complete credential pair, including Vercel Marketplace bindings."""
import os


def redis_credentials():
    for url_key, token_key in (("UPSTASH_REDIS_REST_URL", "UPSTASH_REDIS_REST_TOKEN"),
                               ("KV_REST_API_URL", "KV_REST_API_TOKEN")):
        url, token = os.getenv(url_key, ""), os.getenv(token_key)
        if url.startswith("https://") and token:
            return url, token
    return "", None
