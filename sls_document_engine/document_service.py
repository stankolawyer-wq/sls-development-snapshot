class DocumentService:
    """Єдина точка входу для майбутньої генерації документів SLS."""

    @staticmethod
    def generate_contract_docx(contract):
        from document_generation.services import generate_contract_docx
        return generate_contract_docx(contract)

    @staticmethod
    def generate_intake_questionnaire(intake):
        from document_generation.services import generate_intake_questionnaire
        return generate_intake_questionnaire(intake)

    @staticmethod
    def generate_case_questionnaire(case):
        from document_generation.services import generate_client_questionnaire
        return generate_client_questionnaire(case)
