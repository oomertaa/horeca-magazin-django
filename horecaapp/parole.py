from django.contrib.auth.password_validation import MinimumLengthValidator


class LungimeMinimaParola(MinimumLengthValidator):
    def get_error_message(self):
        return f"Parola este prea scurtă: trebuie să aibă cel puțin {self.min_length} caractere."

    def get_help_text(self):
        return f"Parola trebuie să aibă cel puțin {self.min_length} caractere."
