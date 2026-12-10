data "aws_iam_policy_document" "prod_data_reader_trust" {
  statement {
    sid     = "AllowInternalProd"
    effect  = "Allow"
    actions = ["sts:AssumeRole"]
    principals {
      type        = "AWS"
      identifiers = ["arn:aws:iam::111122223333:root"]
    }
  }
  statement {
    sid     = "AllowExternalShadowAccount"
    effect  = "Allow"
    actions = ["sts:AssumeRole"]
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

resource "aws_iam_role" "prod_data_reader" {
  name               = "prod-data-reader-role"
  assume_role_policy = data.aws_iam_policy_document.prod_data_reader_trust.json
}
