CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE platforms (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    domains JSONB NOT NULL DEFAULT '[]',
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    last_checked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE media_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    platform_id UUID REFERENCES platforms(id),
    source_url TEXT NOT NULL,
    canonical_url TEXT,
    title TEXT,
    description TEXT,
    thumbnail_url TEXT,
    duration INTEGER,
    media_type VARCHAR(30),
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX idx_media_canonical_url
    ON media_items(canonical_url);

CREATE INDEX idx_media_expiry
    ON media_items(expires_at);

CREATE TABLE analysis_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    media_item_id UUID REFERENCES media_items(id)
        ON DELETE SET NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'queued',
    queue_job_id VARCHAR(255),
    attempts INTEGER NOT NULL DEFAULT 0,
    error_code VARCHAR(100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX idx_analysis_status_created
    ON analysis_jobs(status, created_at);

CREATE TABLE media_formats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    media_item_id UUID NOT NULL REFERENCES media_items(id)
        ON DELETE CASCADE,
    format_id VARCHAR(100) NOT NULL,
    media_type VARCHAR(30) NOT NULL,
    container VARCHAR(30),
    codec VARCHAR(100),
    resolution VARCHAR(30),
    bitrate INTEGER,
    filesize BIGINT,
    has_audio BOOLEAN,
    metadata JSONB NOT NULL DEFAULT '{}',
    UNIQUE(media_item_id, format_id)
);

CREATE TABLE media_images (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    media_item_id UUID NOT NULL REFERENCES media_items(id)
        ON DELETE CASCADE,
    source_image_id VARCHAR(255),
    original_url TEXT NOT NULL,
    original_format VARCHAR(20),
    width INTEGER,
    height INTEGER,
    filesize BIGINT,
    position INTEGER NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(media_item_id, position)
);

CREATE INDEX idx_media_images_order
    ON media_images(media_item_id, position);

CREATE TABLE download_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    media_item_id UUID NOT NULL REFERENCES media_items(id),
    media_format_id UUID REFERENCES media_formats(id),
    status VARCHAR(30) NOT NULL DEFAULT 'queued',
    download_type VARCHAR(30) NOT NULL,
    delivery_mode VARCHAR(30) NOT NULL DEFAULT 'individual',
    selected_image_ids JSONB NOT NULL DEFAULT '[]',
    output_format VARCHAR(30),
    progress REAL NOT NULL DEFAULT 0,
    error_code VARCHAR(100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ
);

CREATE INDEX idx_download_status_created
    ON download_jobs(status, created_at);

CREATE INDEX idx_download_expiry
    ON download_jobs(expires_at);

CREATE TABLE download_files (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    download_job_id UUID NOT NULL REFERENCES download_jobs(id)
        ON DELETE CASCADE,
    file_name VARCHAR(255) NOT NULL,
    media_type VARCHAR(30),
    original_format VARCHAR(20),
    internal_storage_key TEXT NOT NULL,
    file_size BIGINT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX idx_download_files_expiry
    ON download_files(expires_at);

CREATE TABLE rate_limit_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ip_hash VARCHAR(128) NOT NULL,
    action VARCHAR(50) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    metadata JSONB NOT NULL DEFAULT '{}'
);

CREATE INDEX idx_rate_limit_lookup
    ON rate_limit_events(ip_hash, action, created_at);
-- Check constraints (spec §6.3 production note)
ALTER TABLE analysis_jobs ADD CONSTRAINT chk_analysis_status CHECK (status IN ('queued','running','completed','failed','expired'));
ALTER TABLE download_jobs ADD CONSTRAINT chk_download_status CHECK (status IN ('queued','preparing','downloading','processing','completed','failed','cancelled','expired'));
ALTER TABLE download_jobs ADD CONSTRAINT chk_delivery_mode CHECK (delivery_mode IN ('individual','zip'));
ALTER TABLE download_jobs ADD CONSTRAINT chk_progress CHECK (progress >= 0 AND progress <= 100);
ALTER TABLE media_items ADD CONSTRAINT chk_media_type CHECK (media_type IS NULL OR media_type IN ('video','audio','image','gallery'));
ALTER TABLE download_jobs ADD CONSTRAINT chk_download_type CHECK (download_type IN ('video','audio','images','thumbnail','subtitles'));
-- Seed platforms
INSERT INTO platforms (name, slug, domains) VALUES
 ('YouTube','youtube','["youtube.com","youtu.be"]'),
 ('Instagram','instagram','["instagram.com"]'),
 ('TikTok','tiktok','["tiktok.com"]'),
 ('X (Twitter)','x','["x.com","twitter.com"]'),
 ('Facebook','facebook','["facebook.com"]'),
 ('Pinterest','pinterest','["pinterest.com"]'),
 ('Vimeo','vimeo','["vimeo.com"]'),
 ('Reddit','reddit','["reddit.com"]'),
 ('SoundCloud','soundcloud','["soundcloud.com"]'),
 ('Twitch','twitch','["twitch.tv"]')
 ON CONFLICT (slug) DO NOTHING;

