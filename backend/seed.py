from db import Base, Requirement, Session, engine

REQUIREMENTS = [
    ("a", "Security owner", "The policy names a person or role responsible for information security."),
    ("b", "Review frequency", "The policy states how often it is reviewed."),
    ("c", "Incident reporting", "The policy requires staff to report security incidents and says to whom."),
    ("d", "Access control", "The policy sets rules for passwords or other access controls."),
    ("e", "Personal devices", "The policy covers how company data is handled on personal devices."),
]

def seed():
    Base.metadata.create_all(engine)
    with Session.begin() as s:
        have = {r.code for r in s.query(Requirement)}
        s.add_all(Requirement(code=c, name=n, description=d) for c, n, d in REQUIREMENTS if c not in have)

if __name__ == "__main__":
    seed()
    print("Seeded")
