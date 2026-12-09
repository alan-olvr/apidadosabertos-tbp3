from datetime import datetime
from typing import Generic, Literal, TypeVar
from pydantic import BaseModel, Field, field_validator

T = TypeVar("T")

class PaginaResposta(BaseModel, Generic[T]):
   total : int
   skip : int
   limit : int
   itens: list[T]

class ContratoBase(BaseModel):
    data_contratacao: datetime = Field(..., description="Data de contratação (ISO 8601).")
    codigo_contrato: str = Field(..., min_length=1, max_length=60)
    cod_municipio: str = Field(..., gt=0, description="Código IBGE  de 7 municipios")
    uf: str = Field(..., min_length=2, max_length=2)
    urbano_rural: Literal["Urbano", "Rural"] 
    tipo_pessoa: Literal["PF", "PJ"]
    porte: str = Field(..., min_length=1, max_length=20)
    programa: str = Field(..., min_length=1, max_length=120)
    setor: str = Field(..., min_length=1, max_length=120)
    valor_contratado: float = Field(..., ge=0, description="Valor contratado em reais (>= 0)")

    @field_validator("uf")
    @classmethod
    def validar_uf(cls, v: str) -> str:
        uf = v.strip().upper()
        if len(uf) != 2 or not uf.isalpha():
            raise ValueError("UF deve ser uma sigla de 2 letras.")
        return uf

class ContratoEntrada(ContratoBase):
        pass

class ContratoAtualizacao(ContratoBase):
    data_contratacao: datetime | None = None
    codigo_contrato: str | None = Field(None, min_length=1, max_length=60)
    cod_municipio: int | None = Field(default = None, gt = 0),
    uf: str | None = Field(default = None, min_length=2, max_length=2)
    urbano_rural: Literal["Urbano", "Rural"] | None = None
    tipo_pessoa: Literal["PF", "PJ"] | None = None
    porte: str | None = Field(default = None, min_length=1, max_length=20)
    programa: str | None = Field(default = None, min_length=1, max_length=120)
    setor: str | None = Field(default = None, min_length=1, max_length=120)
    valor_contratado: float | None = Field(default = None, ge=0)

    @field_validator("uf")
    @classmethod
    def normalizar_uf(cls, v: str | None) -> str | None:
        if v is None:
            return None
        uf = v.strip().upper()
        if len(uf) != 2 or not uf.isalpha():
            raise ValueError("UF deve ser uma sigla de 2 letras.")
        return uf

class ContratoSaida(ContratoBase):
    id: str


class RegiaoSiglaNome(BaseModel):
    sigla: str 
    nome: str 

class SubdivisaoIBGE(BaseModel):
    id: int
    nome: str

class MunicipioEntrada(BaseModel):
    id: int = Field(..., gt=0, description="Código IBGE do município (7 dígitos).")
    nome: str = Field(..., min_length=1, max_length=100)
    uf: str = Field(..., min_length=2, max_length=2)
    regiao: RegiaoSiglaNome
    mesoregiao: SubdivisaoIBGE | None = None
    microrregiao: SubdivisaoIBGE | None = None
    regiao_imediata: SubdivisaoIBGE | None = None

    @field_validator("uf")
    @classmethod
    def normalizar_uf(cls, v: str) -> str:
        return v.strip().upper()

class MunicipioAtualizacao(BaseModel):
    nome: str | None = Field(default = None, min_length=1, max_length=120)
    uf: str | None = Field(default = None, min_length=2, max_length=2)
    regiao: RegiaoSiglaNome | None = None
    mesoregiao: SubdivisaoIBGE | None = None
    microrregiao: SubdivisaoIBGE | None = None
    regiao_imediata: SubdivisaoIBGE | None = None

    @field_validator("uf")
    @classmethod
    def normalizar_uf(cls, v: str | None) -> str | None:
        return v.strip().upper() if v is not None else None

class MunicipioSaida(MunicipioEntrada):
    qtd_contratos: int = 0
    valor_total: float = 0.0

class UFEntrada(BaseModel):
    id: str = Field(..., min_length=2, max_length=2, description="Sigla da UF (ex: CE)")
    nome: str = Field(..., min_length=2, max_length=60)
    regiao: RegiaoSiglaNome

    @field_validator("id")
    @classmethod
    def normalizar_sigla(cls, v: str) -> str:
        sigla = v.strip().upper()
        if len(sigla) != 2 or not sigla.isalpha():
            raise ValueError("Sigla da UF deve conter 2 letras.")
        return sigla

class UFAtualizacao(BaseModel):
    nome: str | None = Field(default = None, min_length=2, max_length=60)
    regiao: RegiaoSiglaNome | None = None

class UFSaida(UFEntrada):
    qtd_municipios: int = 0
    qtd_contratos: int = 0
    valor_total: float = 0.0
    valor_medio: float = 0.0
    data_primeiro_contrato: datetime | None = None
    data_ultimo_contrato: datetime | None = None


class ProgramaEntrada(BaseModel):
    nome: str = Field(..., min_length=1, max_length=120)
    ufs_atuantes: list[str] = Field(default_factory=list)
    setores: list[str] = Field(default_factory=list)


class ProgramaAtualizacao(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=120)
    ufs_atuantes: list[str] | None = None
    setores: list[str] | None = None


class ProgramaSaida(ProgramaEntrada):
    id: str
    qtd_contratos: int = 0
    valor_total: float = 0.0
    valor_medio: float = 0.0
    valor_maximo: float = 0.0
    qtd_pf: int = 0
    qtd_pj: int = 0

class SetorEntrada(BaseModel):
    nome: str = Field(..., min_length=1, max_length=120)
    ufs_atuantes: list[str] = Field(default_factory=list)
    programas: list[str] = Field(default_factory=list)


class SetorAtualizacao(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=120)
    ufs_atuantes: list[str] | None = None
    programas: list[str] | None = None


class SetorSaida(SetorEntrada):
    id: str
    qtd_contratos: int = 0
    valor_total: float = 0.0
    valor_medio: float = 0.0
    valor_maximo: float = 0.0
    qtd_pf: int = 0
    qtd_pj: int = 0
