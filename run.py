from app import create_app
import os

app = create_app()

if __name__ == "__main__":
    if os.environ.get("MARMITAS_HTTPS") == "1":
        certificado = os.environ.get("MARMITAS_CERTIFICADO")
        chave_tls = os.environ.get("MARMITAS_CHAVE_TLS")
        if not certificado or not chave_tls:
            raise RuntimeError("Configure MARMITAS_CERTIFICADO e MARMITAS_CHAVE_TLS para HTTPS.")
        app.run(port=5050, ssl_context=(certificado, chave_tls))
    else:
        app.run(port=5050)
