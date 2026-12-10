# Final submitted file excerpt: _modules/backend-resources/iam.tf (lines 68-98)
68:     actions = [
69:       "kms:GenerateDataKey",
70:       "kms:Decrypt",
71:       "kms:Encrypt",
72:       "kms:ReEncrypt*",
73:     ]
74:     resources = [
75:       aws_kms_key.sns_kms_key.arn
76:     ]
77:   }
78: 
79:   statement {
80:     effect = "Allow"
81:     actions = [
82:       "s3:GetObjectAcl",
83:       "s3:PutObject",
84:       "s3:PutObjectAcl",
85:       "s3:GetObject",
86:     ]
87:     resources = [
88:       "arn:aws:s3:::${var.backend_s3_bucket}/*"
89:     ]
90:   }
91: 
92:   # subdomain creation
93:   statement {
94:     effect = "Allow"
95:     actions = [
96:       "route53:ChangeResourceRecordSets",
97:       "route53:ListResourceRecordSets"
98:     ]
