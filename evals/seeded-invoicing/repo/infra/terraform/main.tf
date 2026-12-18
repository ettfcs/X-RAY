# Production stack for faturaci-api (about 200 active businesses, peak ~5 requests per second)

provider "aws" { region = "eu-central-1" }

resource "aws_db_instance" "main" {
  identifier            = "faturaci-prod"
  engine                = "postgres"
  instance_class        = "db.r6g.4xlarge"
  allocated_storage     = 2000
  storage_type          = "io2"
  iops                  = 20000
  multi_az              = true
  backup_retention_period = 0
  publicly_accessible   = true
}

resource "aws_ecs_service" "api" {
  name            = "api"
  cluster         = "faturaci-production"
  desired_count   = 12
  launch_type     = "FARGATE"
  task_definition = aws_ecs_task_definition.api.arn
}

resource "aws_ecs_task_definition" "api" {
  family                   = "faturaci-api"
  cpu                      = 4096
  memory                   = 16384
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  container_definitions    = jsonencode([{ name = "api", image = "faturaci-api:latest", portMappings = [{ containerPort = 8080 }] }])
}

resource "aws_nat_gateway" "a" { allocation_id = "eipalloc-0a" subnet_id = "subnet-0a" }
resource "aws_nat_gateway" "b" { allocation_id = "eipalloc-0b" subnet_id = "subnet-0b" }
resource "aws_nat_gateway" "c" { allocation_id = "eipalloc-0c" subnet_id = "subnet-0c" }

resource "aws_elasticache_cluster" "cache" {
  cluster_id      = "faturaci-cache"
  engine          = "redis"
  node_type       = "cache.r6g.2xlarge"
  num_cache_nodes = 1
}
