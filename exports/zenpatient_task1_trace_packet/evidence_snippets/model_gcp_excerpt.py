// Final submitted file excerpt: healthspan-ai/src/modelInvoke/model_gcp.py (lines 50-68)
50:         
51:         requiredFields = ["private_key_id", "private_key", "client_email", "client_id", "client_x509_cert_url"]
52:         missingFields = [field for field in requiredFields if not credentialsData.get(field)]
53:         
54:         if missingFields:
55:             raise ModelConfigurationError("gcp", f"Missing required GCP credentials: {missingFields}")
56:         
57:         credentialsFile = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
58:         json.dump(credentialsData, credentialsFile)
59:         credentialsFile.close()
60:         
61:         os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = credentialsFile.name
62:                 
63:         self.client = genai.Client(
64:             vertexai=True,
65:             project=self.projectId,
66:             location=self.location,
67:         )
68:     
