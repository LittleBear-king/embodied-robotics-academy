"""Offline fictional encoder/board contract and trace checking. No hardware I/O."""
from dataclasses import dataclass
from fractions import Fraction as Q


@dataclass(frozen=True)
class Carrier:
    revision: str
    ic: str
    mode: str
    data_symbol: str
    clock_symbol: str | None
    active_select: bool


CARRIERS=(
    Carrier("carrier-paper-s","IC-paper-2","SSI","port-Q","port-R",False),
    Carrier("carrier-paper-b","IC-paper-2","SPI","port-Q","port-T",True),
    Carrier("carrier-paper-d","IC-paper-2","PWM","port-Q",None,False),
)
CONTRACTS={x.revision:x for x in CARRIERS}


def identify(board):
    # Matching a printed signal label alone is never enough.
    if board.revision not in CONTRACTS or CONTRACTS[board.revision]!=board:
        raise ValueError("fictional IC, carrier revision and exposed functions must all match")
    return board.mode


def binary_gray(g):
    b=0
    while g:
        b^=g
        g>>=1
    return b


def sample_ssi(board, bits, synthetic_delimiter):
    if identify(board)!="SSI" or synthetic_delimiter!="complete":
        raise ValueError("SSI scenario and explicit complete frame required")
    if len(bits)!=12 or set(bits)-{"0","1"}:
        raise ValueError("malformed word")
    if bits.count("1")%2 or bits[10]!="1":
        return {"status":"invalid_sample_or_parity"}
    return {"status":"paper_angle","cycle":Q(binary_gray(int(bits[:10],2)),1024)}


def sample_spi(board, bits, selected, phase_tag):
    if identify(board)!="SPI" or selected is not True or phase_tag!="prealigned-fixture":
        raise ValueError("SPI scenario requires captured select and approved trace phase tag")
    if len(bits)!=12 or set(bits)-{"0","1"}:
        raise ValueError("malformed word")
    if bits[10:]!="00":
        return {"status":"paper_device_status_not_ready"}
    return {"status":"paper_angle","cycle":Q(int(bits[:10],2),1024)}


def sample_pwm(board, high_tick, period_tick, same_cycle=True):
    if identify(board)!="PWM":
        raise ValueError("PWM scenario required")
    if not same_cycle or not 900<=period_tick<=1100 or not 0<high_tick<period_tick:
        return {"status":"invalid_time_window"}
    d=Q(high_tick)/Q(period_tick)
    lo,hi=Q(1,8),Q(7,8)
    return ({"status":"paper_angle","duty":d,"cycle":(d-lo)/(hi-lo)} if lo<=d<=hi
            else {"status":"outside_paper_duty_model"})


if __name__=="__main__":
    s,b,d=CARRIERS
    # Paper encoding for 341, valid=1, even parity.
    print("SSI",sample_ssi(s,"011111111110","complete"))
    # Same value encoded as a 10-bit binary field with a separate two-bit ready tag.
    print("SPI",sample_spi(b,"010101010100",True,"prealigned-fixture"))
    print("PWM",sample_pwm(d,250,1000),sample_pwm(d,250,900))
