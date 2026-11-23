-- Optimos PostgreSQL schema, matching Alembic revision 20261104_0006.
-- Apply to a new, empty database. Alembic remains the application migration source.

BEGIN;

CREATE TABLE feature_costs (
    id SERIAL PRIMARY KEY,
    feature_key VARCHAR(128) NOT NULL UNIQUE,
    credit_cost INTEGER NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_by INTEGER
);

CREATE INDEX ix_feature_costs_id ON feature_costs (id);
CREATE INDEX ix_feature_costs_feature_key ON feature_costs (feature_key);
CREATE INDEX ix_feature_costs_created_at ON feature_costs (created_at);

CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR NOT NULL UNIQUE,
    username VARCHAR NOT NULL UNIQUE,
    hashed_password VARCHAR NOT NULL,
    is_active BOOLEAN,
    is_admin BOOLEAN,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_by INTEGER,
    email_verified_at TIMESTAMP WITHOUT TIME ZONE,
    auth_version INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX ix_users_id ON users (id);
CREATE INDEX ix_users_email ON users (email);
CREATE INDEX ix_users_username ON users (username);
CREATE INDEX ix_users_created_at ON users (created_at);

CREATE TABLE global_dataset_items (
    id SERIAL PRIMARY KEY,
    dataset_key VARCHAR(100) NOT NULL,
    item_key VARCHAR(150) NOT NULL,
    title VARCHAR(200) NOT NULL,
    content TEXT NOT NULL,
    tags JSON NOT NULL,
    source VARCHAR(255),
    priority INTEGER NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_by INTEGER,
    CONSTRAINT uq_global_dataset_item_dataset_item UNIQUE (dataset_key, item_key)
);

CREATE INDEX ix_global_dataset_items_id ON global_dataset_items (id);
CREATE INDEX ix_global_dataset_items_dataset_key ON global_dataset_items (dataset_key);
CREATE INDEX ix_global_dataset_items_item_key ON global_dataset_items (item_key);
CREATE INDEX ix_global_dataset_items_priority ON global_dataset_items (priority);
CREATE INDEX ix_global_dataset_items_is_active ON global_dataset_items (is_active);
CREATE INDEX ix_global_dataset_items_created_at ON global_dataset_items (created_at);

CREATE TABLE ai_usage (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users (id),
    action VARCHAR(128) NOT NULL,
    model VARCHAR(128) NOT NULL,
    input_tokens INTEGER,
    output_tokens INTEGER,
    estimated_cost DOUBLE PRECISION,
    credits_charged INTEGER NOT NULL,
    request_id VARCHAR(128),
    status VARCHAR(32) NOT NULL,
    error_message TEXT,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_by INTEGER
);

CREATE INDEX ix_ai_usage_id ON ai_usage (id);
CREATE INDEX ix_ai_usage_user_id ON ai_usage (user_id);
CREATE INDEX ix_ai_usage_action ON ai_usage (action);
CREATE INDEX ix_ai_usage_request_id ON ai_usage (request_id);
CREATE INDEX ix_ai_usage_status ON ai_usage (status);
CREATE INDEX ix_ai_usage_created_at ON ai_usage (created_at);

CREATE TABLE credit_transactions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users (id),
    amount INTEGER NOT NULL,
    transaction_type VARCHAR(64) NOT NULL,
    source VARCHAR(128) NOT NULL,
    reference_id VARCHAR(128),
    request_id VARCHAR(128),
    status VARCHAR(32) NOT NULL,
    description TEXT,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_by INTEGER,
    CONSTRAINT uq_credit_tx_user_request_type UNIQUE (user_id, request_id, transaction_type)
);

CREATE INDEX ix_credit_transactions_id ON credit_transactions (id);
CREATE INDEX ix_credit_transactions_user_id ON credit_transactions (user_id);
CREATE INDEX ix_credit_transactions_transaction_type ON credit_transactions (transaction_type);
CREATE INDEX ix_credit_transactions_source ON credit_transactions (source);
CREATE INDEX ix_credit_transactions_reference_id ON credit_transactions (reference_id);
CREATE INDEX ix_credit_transactions_request_id ON credit_transactions (request_id);
CREATE INDEX ix_credit_transactions_status ON credit_transactions (status);
CREATE INDEX ix_credit_transactions_created_at ON credit_transactions (created_at);
CREATE UNIQUE INDEX uq_credit_tx_billing_purchase_ref
    ON credit_transactions (user_id, reference_id)
    WHERE transaction_type = 'BILLING_PURCHASE' AND reference_id IS NOT NULL;

CREATE TABLE credit_wallets (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users (id),
    balance INTEGER NOT NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_by INTEGER
);

CREATE INDEX ix_credit_wallets_id ON credit_wallets (id);
CREATE INDEX ix_credit_wallets_user_id ON credit_wallets (user_id);
CREATE INDEX ix_credit_wallets_created_at ON credit_wallets (created_at);

CREATE TABLE experiences (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users (id),
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    category VARCHAR(100),
    experience_date TIMESTAMP WITHOUT TIME ZONE,
    importance INTEGER NOT NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_by INTEGER
);

CREATE INDEX ix_experiences_id ON experiences (id);
CREATE INDEX ix_experiences_user_id ON experiences (user_id);
CREATE INDEX ix_experiences_category ON experiences (category);
CREATE INDEX ix_experiences_created_at ON experiences (created_at);

CREATE TABLE notification_preferences (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users (id),
    email_new_message BOOLEAN NOT NULL,
    email_billing BOOLEAN NOT NULL,
    email_security BOOLEAN NOT NULL,
    email_product_updates BOOLEAN NOT NULL,
    email_weekly_summary BOOLEAN NOT NULL,
    push_enabled BOOLEAN NOT NULL,
    push_new_message BOOLEAN NOT NULL,
    push_billing BOOLEAN NOT NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_by INTEGER
);

CREATE INDEX ix_notification_preferences_id ON notification_preferences (id);
CREATE INDEX ix_notification_preferences_user_id ON notification_preferences (user_id);
CREATE INDEX ix_notification_preferences_created_at ON notification_preferences (created_at);

CREATE TABLE opinions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users (id),
    topic VARCHAR(200) NOT NULL,
    opinion TEXT NOT NULL,
    confidence INTEGER,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_by INTEGER
);

CREATE INDEX ix_opinions_id ON opinions (id);
CREATE INDEX ix_opinions_user_id ON opinions (user_id);
CREATE INDEX ix_opinions_topic ON opinions (topic);
CREATE INDEX ix_opinions_created_at ON opinions (created_at);

CREATE TABLE security_settings (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users (id),
    two_factor_enabled BOOLEAN NOT NULL,
    two_factor_method VARCHAR(20),
    two_factor_secret VARCHAR(255),
    session_timeout_minutes INTEGER NOT NULL,
    last_login_at TIMESTAMP WITHOUT TIME ZONE,
    last_login_ip VARCHAR(45),
    password_changed_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    failed_login_attempts INTEGER NOT NULL,
    locked_until TIMESTAMP WITHOUT TIME ZONE,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_by INTEGER
);

CREATE INDEX ix_security_settings_id ON security_settings (id);
CREATE INDEX ix_security_settings_user_id ON security_settings (user_id);
CREATE INDEX ix_security_settings_created_at ON security_settings (created_at);

CREATE TABLE subscriptions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users (id),
    tier VARCHAR,
    status VARCHAR,
    messages_limit INTEGER,
    messages_used INTEGER,
    renews_at TIMESTAMP WITHOUT TIME ZONE,
    cancelled_at TIMESTAMP WITHOUT TIME ZONE,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_by INTEGER,
    usage_resets_at TIMESTAMP WITHOUT TIME ZONE,
    stripe_subscription_id VARCHAR(255),
    stripe_customer_id VARCHAR(255)
);

CREATE INDEX ix_subscriptions_id ON subscriptions (id);
CREATE INDEX ix_subscriptions_user_id ON subscriptions (user_id);
CREATE INDEX ix_subscriptions_tier ON subscriptions (tier);
CREATE INDEX ix_subscriptions_status ON subscriptions (status);
CREATE INDEX ix_subscriptions_renews_at ON subscriptions (renews_at);
CREATE INDEX ix_subscriptions_created_at ON subscriptions (created_at);
CREATE INDEX ix_subscriptions_usage_resets_at ON subscriptions (usage_resets_at);
CREATE UNIQUE INDEX ix_subscriptions_stripe_subscription_id ON subscriptions (stripe_subscription_id);
CREATE INDEX ix_subscriptions_stripe_customer_id ON subscriptions (stripe_customer_id);

CREATE TABLE user_posts (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users (id),
    linkedin_post_id VARCHAR(128),
    content TEXT NOT NULL,
    posted_at TIMESTAMP WITHOUT TIME ZONE,
    impressions INTEGER,
    likes INTEGER,
    comments INTEGER,
    reposts INTEGER,
    engagement_rate DOUBLE PRECISION,
    topic VARCHAR(100),
    post_format VARCHAR(100),
    hook_type VARCHAR(100),
    media_type VARCHAR(100),
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_by INTEGER
);

CREATE INDEX ix_user_posts_id ON user_posts (id);
CREATE INDEX ix_user_posts_user_id ON user_posts (user_id);
CREATE INDEX ix_user_posts_linkedin_post_id ON user_posts (linkedin_post_id);
CREATE INDEX ix_user_posts_topic ON user_posts (topic);
CREATE INDEX ix_user_posts_post_format ON user_posts (post_format);
CREATE INDEX ix_user_posts_created_at ON user_posts (created_at);

CREATE TABLE user_profiles (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users (id),
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    display_name VARCHAR(150),
    bio VARCHAR(500),
    avatar_url VARCHAR(500),
    phone VARCHAR(30),
    timezone VARCHAR(50) NOT NULL,
    language VARCHAR(10) NOT NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_by INTEGER
);

CREATE INDEX ix_user_profiles_id ON user_profiles (id);
CREATE INDEX ix_user_profiles_user_id ON user_profiles (user_id);
CREATE INDEX ix_user_profiles_created_at ON user_profiles (created_at);

CREATE TABLE chats (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users (id),
    subscription_id INTEGER NOT NULL REFERENCES subscriptions (id),
    user_message TEXT NOT NULL,
    ai_response TEXT NOT NULL,
    tokens_used INTEGER,
    request_id VARCHAR(128),
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    updated_by INTEGER
);

CREATE INDEX ix_chats_id ON chats (id);
CREATE INDEX ix_chats_user_id ON chats (user_id);
CREATE INDEX ix_chats_subscription_id ON chats (subscription_id);
CREATE INDEX ix_chats_request_id ON chats (request_id);
CREATE INDEX ix_chats_created_at ON chats (created_at);

CREATE TABLE auth_action_tokens (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    purpose VARCHAR(32) NOT NULL,
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    expires_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    used_at TIMESTAMP WITHOUT TIME ZONE
);

CREATE INDEX ix_auth_action_tokens_user_id ON auth_action_tokens (user_id);
CREATE INDEX ix_auth_action_tokens_purpose ON auth_action_tokens (purpose);
CREATE INDEX ix_auth_action_tokens_expires_at ON auth_action_tokens (expires_at);

CREATE TABLE billing_webhook_receipts (
    id SERIAL PRIMARY KEY,
    provider_event_id VARCHAR(255) NOT NULL UNIQUE,
    event_type VARCHAR(100) NOT NULL,
    processed_at TIMESTAMP WITHOUT TIME ZONE NOT NULL
);

CREATE INDEX ix_billing_webhook_receipts_provider_event_id
    ON billing_webhook_receipts (provider_event_id);

DO $$
DECLARE
    tenant_table TEXT;
BEGIN
    FOREACH tenant_table IN ARRAY ARRAY[
        'user_profiles',
        'notification_preferences',
        'security_settings',
        'subscriptions',
        'credit_wallets',
        'credit_transactions',
        'ai_usage',
        'experiences',
        'opinions',
        'user_posts',
        'chats'
    ]
    LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', tenant_table);
        EXECUTE format(
            'CREATE POLICY tenant_isolation_%I ON %I FOR ALL '
            'USING (COALESCE(NULLIF(current_setting(''app.current_user_is_admin'', true), ''''), ''false'')::boolean '
            'OR user_id = NULLIF(current_setting(''app.current_user_id'', true), '''')::integer) '
            'WITH CHECK (COALESCE(NULLIF(current_setting(''app.current_user_is_admin'', true), ''''), ''false'')::boolean '
            'OR user_id = NULLIF(current_setting(''app.current_user_id'', true), '''')::integer)',
            tenant_table,
            tenant_table
        );
    END LOOP;

    ALTER TABLE users ENABLE ROW LEVEL SECURITY;
    CREATE POLICY tenant_isolation_users ON users
        FOR ALL
        USING (
            COALESCE(NULLIF(current_setting('app.current_user_is_admin', true), ''), 'false')::boolean
            OR id = NULLIF(current_setting('app.current_user_id', true), '')::integer
        )
        WITH CHECK (
            COALESCE(NULLIF(current_setting('app.current_user_is_admin', true), ''), 'false')::boolean
            OR id = NULLIF(current_setting('app.current_user_id', true), '')::integer
        );
END
$$;

COMMIT;