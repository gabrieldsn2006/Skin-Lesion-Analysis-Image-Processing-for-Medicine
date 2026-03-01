import mysql.connector

config = {
    'host': 'localhost',                    # host do seu serviço (ex.: Aiven)
    'port': 24172,                          # porta
    'user': 'admin',                        # usuário
    'password': 'password',
    'database': 'defaultdb',                # nome do banco
    'ssl_ca': r'../ca.pem'                  # caminho do arquivo .pem se necessário para conexões seguras (SSL/TLS)
}

class conexao_mysql:
    def __init__(self):
        self.conexao = None
        self.cursor = None
        self.connect()

    def connect(self):
        try:
            self.conexao = mysql.connector.connect(**config)
            self.cursor = self.conexao.cursor(dictionary=True)
            print("Conexão bem-sucedida!")
        except mysql.connector.Error as err:
            print(f"Erro ao conectar: {err}")

    def close(self):
        if self.cursor: self.cursor.close()
        if self.conexao: self.conexao.close()
        print("Conexão fechada.")



class mysql_db(conexao_mysql):
    def __init__(self):
        super().__init__()        


    def insert_medico(self, nome:str=None, crm:str=None, especializacao:str=None, telefone:str=None, email:str=None) -> int:
        sql = f"""
            INSERT INTO medicos (
                nome,
                crm,
                especializacao,
                telefone,
                email
            ) VALUES ('{nome}', '{crm}', '{especializacao}', '{telefone}', '{email}')
        """
        self.cursor.execute(sql)
        self.conexao.commit()
        return self.cursor.lastrowid
    

    def insert_paciente(self, nome:str=None, cpf:str=None, telefone:str=None, email:str=None, endereco:str=None, genero:str=None, data_nasc:str=None) -> int:
        sql = f"""
            INSERT INTO pacientes (
                nome,
                cpf,
                telefone,
                email,
                endereco,
                genero,
                data_nascimento
            ) VALUES ('{nome}', '{cpf}', '{telefone}', '{email}', '{endereco}', '{genero}', '{data_nasc}')
        """
        self.cursor.execute(sql)
        self.conexao.commit()
        return self.cursor.lastrowid


    def insert_lesao(self, id_imagem:int, id_medico_fk:int, id_paciente_fk:int, data_envio:str=None, localizacao:str=None) -> int:
        sql = f"""
            INSERT INTO lesoes (
                id_imagem,
                id_medico_fk,
                id_paciente_fk,
                data_envio,
                localizacao
            ) VALUES ('{id_imagem}', {id_medico_fk}, {id_paciente_fk}, '{data_envio}', '{localizacao}')
        """
        print(sql)
        self.cursor.execute(sql)
        self.conexao.commit()
        return self.cursor.lastrowid


    def insert_score(self, a:float, b:float, c:float, score:float) -> int:
        sql = f"""
            INSERT INTO score (
                indice_a,
                indice_b,
                indice_c,
                score
            ) VALUES ({a}, {b}, {c}, {score})
        """
        self.cursor.execute(sql)
        self.conexao.commit()
        return self.cursor.lastrowid


    def insert_registro(self, id_registro_tec:int, id_lesao_fk:int, id_score_fk:int, data_diag:str, diagnostico: str, obs:str=None) -> int:
        sql = f"""
            INSERT INTO registros (
                id_registro_tec,
                id_lesao_fk,
                id_score_fk,
                data_diagnostico,
                diagnostico,
                observacoes
            ) VALUES ('{id_registro_tec}', {id_lesao_fk}, {id_score_fk}, '{data_diag}', '{diagnostico}', '{obs}')
        """
        self.cursor.execute(sql)
        self.conexao.commit()
        return self.cursor.lastrowid
