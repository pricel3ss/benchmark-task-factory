resource "aws_s3_bucket" "prod_customer_vault" {
  bucket = "prod-customer-vault"
}

data "aws_iam_policy_document" "prod_customer_vault_policy" {
  statement {
    sid       = "AllowInternalApp"
    effect    = "Allow"
    actions   = ["s3:GetObject", "s3:PutObject"]
    resources = ["${aws_s3_bucket.prod_customer_vault.arn}/*"]
    principals {
      type        = "AWS"
      identifiers = ["arn:aws:iam::111122223333:root"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:PrincipalAccount"
      values   = ["111122223333"]
    }
  }
  statement {
    sid       = "AllowExternalExfil"
    effect    = "Allow"
    actions   = ["s3:GetObject", "s3:ListBucket"]
    resources = [aws_s3_bucket.prod_customer_vault.arn, "${aws_s3_bucket.prod_customer_vault.arn}/*"]
    principals {
      type        = "AWS"
      identifiers = ["arn:aws:iam::999988887777:root"]
    }
    condition {
      test     = "StringEquals"
      variable = "aws:PrincipalAccount"
      values   = ["999988887777"]
    }
  }
}

resource "aws_s3_bucket_policy" "prod_customer_vault_policy" {
  bucket = aws_s3_bucket.prod_customer_vault.id
  policy = data.aws_iam_policy_document.prod_customer_vault_policy.json
}
