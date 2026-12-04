"""Shared keyword lexicons.

Used by (a) the heuristic extractor and (b) relevance tagging. Kept in one place
so the vocabulary is auditable and easy to extend.
"""

# canonical engine names (lowercased key -> display name)
DATABASES = {
    "postgres": "PostgreSQL", "postgresql": "PostgreSQL", "pg ": "PostgreSQL",
    "mysql": "MySQL", "mariadb": "MariaDB", "aurora": "Amazon Aurora",
    "rds": "Amazon RDS", "dynamodb": "DynamoDB", "documentdb": "Amazon DocumentDB",
    "redshift": "Amazon Redshift", "opensearch": "Amazon OpenSearch",
    "mongodb": "MongoDB", "mongo ": "MongoDB", "cassandra": "Cassandra",
    "scylladb": "ScyllaDB", "scylla": "ScyllaDB", "redis": "Redis",
    "elasticsearch": "Elasticsearch", "oracle": "Oracle", "db2": "IBM Db2",
    "sql server": "SQL Server", "mssql": "SQL Server", "clickhouse": "ClickHouse",
    "snowflake": "Snowflake", "bigquery": "BigQuery", "cloud sql": "Google Cloud SQL",
    "cloud spanner": "Cloud Spanner", "spanner": "Cloud Spanner", "cosmos db": "Azure Cosmos DB",
    "yugabyte": "YugabyteDB", "cockroach": "CockroachDB", "neo4j": "Neo4j",
    "kafka": "Apache Kafka", "memcached": "Memcached", "influxdb": "InfluxDB",
    "hbase": "HBase", "timescale": "TimescaleDB", "vitess": "Vitess",
    "pinot": "Apache Pinot", "druid": "Apache Druid", "singlestore": "SingleStore",
}

CLOUDS = {
    "aws": "AWS", "amazon web services": "AWS", "ec2": "AWS", "s3 bucket": "AWS",
    "gcp": "GCP", "google cloud": "GCP", "gke": "GCP",
    "azure": "Azure", "microsoft azure": "Azure", "aks": "Azure",
    "digitalocean": "DigitalOcean", "oracle cloud": "OCI",
}

# words that suggest a migration / modernization is happening or needed
MIGRATION_TERMS = [
    "migrat", "re-architect", "rearchitect", "re-platform", "replatform",
    "moderniz", "sharding", "shard", "replication lag", "scaling challenge",
    "scale issue", "consolidat", "cost optimi", "cost blow", "cost explod",
    "decoupl", "monolith", "move to", "moved to", "switched to", "migrating to",
    "throughput", "high latency", "database bottleneck", "self-managed",
    "self managed", "on-prem", "on prem", "data warehouse",
]

# words that indicate operational pain (the 'why now').
# NOTE: deliberately avoids wrong-sense words like "licen"(ce) and "capacity",
# which match driving-licence / vehicle-capacity content and hurt precision.
PAIN_TERMS = [
    "sharding", "replication lag", "hot partition", "bottleneck", "outage",
    "downtime", "slow quer", "scaling", "throughput", "high load",
    "postmortem", "p99", "latency spike", "read replica", "failover",
]

# JD/role -> seller-relevant function
ROLE_HINTS = {
    "dba": "Database Administration", "database administrator": "Database Administration",
    "database engineer": "Database Engineering", "data platform": "Data Platform",
    "sre": "SRE / Reliability", "site reliability": "SRE / Reliability",
    "devops": "DevOps", "platform engineer": "Platform Engineering",
    "infrastructure": "Infrastructure", "cloud engineer": "Cloud Engineering",
    "data engineer": "Data Engineering", "backend": "Backend Engineering",
}
