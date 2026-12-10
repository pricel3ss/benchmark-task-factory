# Final submitted file excerpt: _modules/s3-logs/main.tf (lines 1-64)
1: data "aws_iam_policy_document" "alb_access_logs_policy" {
2:   statement {
3:     sid       = "DenyInsecureTransport"
4:     effect    = "Deny"
5:     actions   = ["s3:*"]
6:     resources = [aws_s3_bucket.logs_bucket.arn, "${aws_s3_bucket.logs_bucket.arn}/*"]
7:     principals {
8:       type        = "*"
9:       identifiers = ["*"]
10:     }
11:     condition {
12:       test     = "Bool"
13:       variable = "aws:SecureTransport"
14:       values   = ["false"]
15:     }
16:   }
17:   statement {
18:     sid       = "DenyObsoleteTLS"
19:     effect    = "Deny"
20:     actions   = ["s3:*"]
21:     resources = [aws_s3_bucket.logs_bucket.arn, "${aws_s3_bucket.logs_bucket.arn}/*"]
22:     principals {
23:       type        = "*"
24:       identifiers = ["*"]
25:     }
26:     condition {
27:       test     = "NumericLessThan"
28:       variable = "s3:TlsVersion"
29:       values   = ["1.2"]
30:     }
31:     condition {
32:       test     = "Bool"
33:       variable = "aws:PrincipalIsAWSService"
34:       values   = ["false"]
35:     }
36:   }
37: 
38:   statement {
39:     effect = "Allow"
40:     principals {
41:       type        = "Service"
42:       identifiers = ["logdelivery.elasticloadbalancing.amazonaws.com"]
43:     }
44:     actions = [
45:       "s3:PutObject",
46:     ]
47:     resources = [
48:       "arn:aws:s3:::${var.s3_bucket_name}/${local.alb_logs_prefix}/AWSLogs/${data.aws_caller_identity.current.account_id}/*"
49:     ]
50:   }
51: }
52: 
53: resource "aws_s3_bucket" "logs_bucket" {
54:   lifecycle {
55:     prevent_destroy = true
56:   }
57:   bucket = var.s3_bucket_name
58:   tags   = local.tags
59: }
60: 
61: resource "aws_s3_bucket_policy" "alb_access_logs_bucket_policy" {
62:   bucket = aws_s3_bucket.logs_bucket.id
63:   policy = data.aws_iam_policy_document.alb_access_logs_policy.json
64: }
