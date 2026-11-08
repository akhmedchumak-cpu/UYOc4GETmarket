class Product(Base):
    __tablename__ = "products"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    price = Column(Numeric(10,2))
    category_id = Column(ForeignKey("categories.id"))
    images = Column(ARRAY(String))  # список URL изображений
    sizes = Column(ARRAY(String))   # S, M, L...
    release_date = Column(DateTime, default=func.now())
    is_special = Column(Boolean, default=False) # для SPECIAL раздела