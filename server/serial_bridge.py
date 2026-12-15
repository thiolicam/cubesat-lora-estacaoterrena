import json
import os
import queue
import threading
import time

import paho.mqtt.client as mqtt
import serial

import banco
from banco_comum import agora

# 1. Porta serial da Estação Terrena
# Ex: "COM3" no Windows, "/dev/ttyUSB0" no Linux ou "socket://127.0.0.1:7000" no simulador
PORTA_SERIAL = os.environ.get("ESTACAO_SERIAL", "COM3")
BAUD_RATE = 115200
ESPERA_LEITURA_S = 0.2  # intervalo máximo para verificar se há comando na fila
BUFFER_SERIAL = 65536  # bytes guardados pelo sistema enquanto a ponte espera o banco
ESPERA_RECONEXAO_S = 2  # se a porta cair, tenta reabrir nesse intervalo

# 2. Broker MQTT local e tópicos definidos em docs/protocolo.md
# Endereço IPv4 explícito: "localhost" pode cair em outro broker na mesma porta (como um container
# Docker em ::1), e as mensagens somem sem nenhum erro para quem assina no outro.
BROKER = os.environ.get("ESTACAO_MQTT_HOST", "127.0.0.1")
PORTA_MQTT = int(os.environ.get("ESTACAO_MQTT_PORTA", "1883"))
TOPICO_BRUTO = "cubesat/telemetry/raw"
TOPICO_DECODIFICADO = "cubesat/telemetry/parsed"
TOPICO_ENLACE = "groundstation/link/stats"
TOPICO_STATUS = "groundstation/status"
TOPICO_COMANDO = "cubesat/command/send"
TOPICO_ACK = "cubesat/command/ack"
ESPERA_CONEXAO_MQTT = 2  # segundos

# 3. Banco de dados: no MongoDB, o banco "estacao"; no SQLite, o arquivo estacao.db
DB_PATH = os.environ.get("ESTACAO_DB", os.path.join(os.path.dirname(__file__), '..', 'estacao.db'))

# 4. Comandos: quanto esperar pelo ACK e por quanto tempo um pendente ainda pode ser enviado
ESPERA_ACK_S = int(os.environ.get("ESTACAO_ESPERA_ACK", "10"))
VALIDADE_PENDENTE_S = 30
# A placa imprime cerca de 15 linhas por pacote: consultar a fila a cada linha atrasaria a leitura
INTERVALO_COMANDOS_S = 0.5
PAUSA_COMANDOS_S = 15  # sem resposta do banco, quanto esperar para consultar a fila de novo

TIPO_ACK = 3
# Sem estes campos, a linha veio de outro firmware, e gravá-la criaria um registro vazio
CAMPOS_OBRIGATORIOS = ("cubesat_id", "tipo", "contador")
CAMPOS_ENLACE = ("receptor_id", "frequencia_mhz", "rssi", "snr", "validos", "invalidos", "estranhos")

# Com vários receptores há uma ponte por estação, mas só uma pode transmitir os comandos
ENVIA_COMANDOS = os.environ.get("ESTACAO_ENVIA_COMANDOS", "1") != "0"


class LeitorDeLinhas:
    """Só entrega linhas completas.

    O readline devolve o que tiver quando o tempo de espera acaba; sem guardar esse pedaço,
    uma linha que chegasse nesse instante seria dividida, e o pacote, perdido.
    """

    def __init__(self, porta):
        self.porta = porta
        self.parcial = b""

    def ler(self):
        self.parcial += self.porta.readline()
        if not self.parcial.endswith(b"\n"):
            return None
        linha, self.parcial = self.parcial, b""
        return linha.decode('utf-8', errors='ignore').strip()


def mensagem_status(estado):
    return json.dumps({"estado": estado, "porta_serial": PORTA_SERIAL})


def mensagens_telemetria(dados):
    """Monta os pares (tópico, conteúdo) de um pacote recebido."""
    decodificado = {campo: valor for campo, valor in dados.items() if campo != "raw"}
    enlace = {campo: dados.get(campo) for campo in CAMPOS_ENLACE}
    mensagens = [
        (TOPICO_DECODIFICADO, json.dumps(decodificado)),
        (TOPICO_ENLACE, json.dumps(enlace)),
    ]
    if dados.get("raw"):
        mensagens.insert(0, (TOPICO_BRUTO, dados["raw"]))
    return mensagens


class Gravador:
    """Grava em segundo plano, na ordem, e repete até conseguir.

    Com o banco na nuvem, a internet pode cair: os dados esperam na memória, e a ponte continua
    lendo a placa. O que ainda estiver esperando quando a ponte for encerrada se perde.
    """

    def __init__(self, espera_s=ESPERA_RECONEXAO_S):
        self.espera_s = espera_s
        self.fila = queue.Queue()
        self.falhando = False
        threading.Thread(target=self._trabalhar, daemon=True).start()

    def adicionar(self, gravacao):
        self.fila.put(gravacao)

    def _trabalhar(self):
        while True:
            gravacao = self.fila.get()
            while True:
                try:
                    gravacao()
                    break
                except banco.ERROS_TEMPORARIOS as e:
                    if not self.falhando:
                        print(f"❌ [Erro no banco] {type(e).__name__}. Os pacotes ficam guardados na memória, "
                              "e a ponte segue tentando gravar.")
                    self.falhando = True
                    time.sleep(self.espera_s)
                except Exception as e:
                    # Um erro nos próprios dados se repetiria para sempre e seguraria a fila
                    print(f"❌ [Erro no banco] Falha ao gravar o pacote: {e}")
                    break
            if self.falhando:
                print(f"✅ [Banco] Gravação retomada; {self.fila.qsize()} na espera.")
                self.falhando = False
            self.fila.task_done()

    def encerrar(self, limite_s=5):
        """Espera o que falta gravar; devolve quantas gravações ficaram de fora."""
        fim = time.monotonic() + limite_s
        while self.fila.unfinished_tasks and time.monotonic() < fim:
            time.sleep(0.05)
        return self.fila.unfinished_tasks


gravador = Gravador()


def salvar_no_banco(dados):
    # A hora é a da recepção, mesmo que a gravação só aconteça minutos depois
    dados = {**dados, "data_hora": agora()}

    def gravar():
        banco.gravar_pacote(DB_PATH, dados)
        print(f"💾 [Banco] Pacote gravado com sucesso em {banco.descrever(DB_PATH)}!")

    gravador.adicionar(gravar)


def publicar(cliente, mensagens, descricao):
    resultados = [cliente.publish(topico, conteudo) for topico, conteudo in mensagens]
    if all(r.rc == mqtt.MQTT_ERR_SUCCESS for r in resultados):
        print(f"🔄 [MQTT] {descricao} publicada")
    else:
        print(f"⚠️ [MQTT] {descricao} não publicada: broker indisponível.")


def criar_cliente_mqtt():
    """Conecta em segundo plano e reconecta sozinho se o broker cair ou iniciar depois."""
    conectado = threading.Event()

    def ao_conectar(cliente, _dados, _flags, codigo, _propriedades):
        if codigo.is_failure:
            print(f"⚠️ [MQTT] Broker recusou a conexão: {codigo}")
            return
        cliente.publish(TOPICO_STATUS, mensagem_status("online"), retain=True)
        print("✅ Conectado ao Broker MQTT com sucesso!")
        conectado.set()

    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    cliente.on_connect = ao_conectar
    # Se a ponte cair sem avisar, o próprio broker publica que a estação ficou offline
    cliente.will_set(TOPICO_STATUS, mensagem_status("offline"), retain=True)
    cliente.reconnect_delay_set(min_delay=1, max_delay=30)
    cliente.connect_async(BROKER, PORTA_MQTT, 60)
    cliente.loop_start()
    if not conectado.wait(ESPERA_CONEXAO_MQTT):
        print(f"⚠️ Aviso: Broker MQTT indisponível em {BROKER}:{PORTA_MQTT}. "
              "Os dados serão salvos no banco, e a ponte seguirá tentando conectar.")
    return cliente


def encerrar_cliente_mqtt(cliente):
    if cliente.is_connected():
        aviso = cliente.publish(TOPICO_STATUS, mensagem_status("offline"), retain=True)
        aviso.wait_for_publish(timeout=1)
        cliente.disconnect()
    cliente.loop_stop()


def processar_ack(cliente, dados):
    def registrar():
        encontrado = banco.registrar_ack(
            DB_PATH, dados.get("comando_id"), dados.get("status"),
            dados.get("rssi"), dados.get("snr"), dados.get("receptor_id"),
        )
        if encontrado:
            print(f"📨 ACK do comando {dados.get('comando_id')}: status {dados.get('status')}")
        else:
            print(f"⚠️ ACK ignorado: nenhum comando {dados.get('comando_id')} aguardava resposta.")

    gravador.adicionar(registrar)
    publicar(cliente, [(TOPICO_ACK, json.dumps(dados))], "Confirmação de comando")


def processar_linha(cliente, linha):
    # A estação imprime uma linha JSON por pacote válido; as demais são para leitura humana
    if not (linha.startswith("{") and linha.endswith("}")):
        return
    try:
        dados = json.loads(linha)
    except json.JSONDecodeError:
        print(f"⚠️ Aviso: Linha recebida não é um JSON válido: {linha}")
        return
    if dados.get("tipo") == TIPO_ACK:
        processar_ack(cliente, dados)
        return
    faltando = [campo for campo in CAMPOS_OBRIGATORIOS if dados.get(campo) is None]
    if faltando:
        print(f"⚠️ Pacote ignorado: faltam os campos {', '.join(faltando)}. "
              "Confira se a placa está com o firmware de firmware/ground-station.")
        return
    salvar_no_banco(dados)
    publicar(cliente, mensagens_telemetria(dados), f"Telemetria do pacote {dados.get('contador')}")


def atender_comandos(cliente, porta):
    """Transmite o próximo comando da fila, se o rádio estiver livre."""
    banco.expirar_comandos(DB_PATH, ESPERA_ACK_S, VALIDADE_PENDENTE_S)
    comando = banco.proximo_comando(DB_PATH)
    if comando is None:
        return
    comando_id = comando["id"] % 65536
    porta.write(f"CMD {comando_id} {comando['cubesat_id']} {comando['codigo']} {comando['parametro']}\n".encode())
    banco.marcar_enviado(DB_PATH, comando["id"])
    print(f"📤 Comando {comando_id} enviado à estação: código {comando['codigo']}, parâmetro {comando['parametro']}")
    conteudo = json.dumps({
        "comando_id": comando_id, "cubesat_id": comando["cubesat_id"],
        "codigo": comando["codigo"], "parametro": comando["parametro"],
    })
    publicar(cliente, [(TOPICO_COMANDO, conteudo)], "Envio de comando")


def atender_porta(cliente):
    """Lê a estação até a porta falhar; a falha sobe como SerialException."""
    serial_esp32 = serial.serial_for_url(PORTA_SERIAL, BAUD_RATE, timeout=ESPERA_LEITURA_S)
    try:
        print(f"✅ Conectado à porta serial {PORTA_SERIAL}. Aguardando pacotes...")
        if hasattr(serial_esp32, "set_buffer_size"):
            serial_esp32.set_buffer_size(rx_size=BUFFER_SERIAL)
        leitor = LeitorDeLinhas(serial_esp32)
        proxima_consulta = 0
        while True:
            linha = leitor.ler()
            if linha:
                processar_linha(cliente, linha)
            # Sem o banco não há fila de comandos para consultar, e cada tentativa pararia a leitura
            if ENVIA_COMANDOS and not gravador.falhando and time.monotonic() >= proxima_consulta:
                proxima_consulta = time.monotonic() + INTERVALO_COMANDOS_S
                try:
                    atender_comandos(cliente, serial_esp32)
                except banco.ERROS_TEMPORARIOS as e:
                    print(f"⚠️ [Comandos] Banco indisponível ({type(e).__name__}); nova consulta em "
                          f"{PAUSA_COMANDOS_S} s.")
                    proxima_consulta = time.monotonic() + PAUSA_COMANDOS_S
    finally:
        serial_esp32.close()


def main():
    banco.preparar_banco(DB_PATH)
    print(f"--- Iniciando Ponte Serial -> MQTT & {banco.descrever(DB_PATH)} ---")
    cliente = criar_cliente_mqtt()
    ultimo_erro = None
    try:
        while True:
            try:
                atender_porta(cliente)
            except serial.SerialException as e:
                # No simulador, a conexão encerrada é o fim da simulação
                if PORTA_SERIAL.startswith("socket://"):
                    print(f"❌ Erro na porta serial {PORTA_SERIAL}: {e}.")
                    break
                # Um cabo que mexe faz a porta sumir por um instante: a ponte não pode parar por isso
                if str(e) != ultimo_erro:
                    print(f"❌ Erro na porta serial {PORTA_SERIAL}: {e}. Verifique se a placa está conectada "
                          f"e se o Monitor Serial do PlatformIO está fechado. Tentando de novo a cada "
                          f"{ESPERA_RECONEXAO_S} s...")
                    ultimo_erro = str(e)
                time.sleep(ESPERA_RECONEXAO_S)
    except KeyboardInterrupt:
        print("\n🛑 Ponte Serial encerrada pelo utilizador.")
    finally:
        perdidos = gravador.encerrar()
        if perdidos:
            print(f"⚠️ {perdidos} gravações não chegaram ao banco antes do encerramento.")
        encerrar_cliente_mqtt(cliente)


if __name__ == "__main__":
    main()
