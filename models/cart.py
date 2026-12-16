from sqlalchemy import *
from sqlalchemy.orm import backref
from extensions import db

class Cart(db.Model):
    __tablename__ = "carts"
    id = Column(Integer,primary_key=True)
    status = Column(String , default="pending")
    user_id = Column(Integer , ForeignKey("users.id") , nullable=False)
    user = db.relationship("User" , backref=backref("carts" , lazy="dynamic"))

    def total_price(self):
        total = 0
        for item in self.cart_items:
            #t mokhaffaf total har mahsol ast  va total mokhaffaf total kol sabad ast
            t = item.price * item.quantity
            total +=t
        return total
    def get_status_persian(self):
        if self.status == "pending":
            return "در انتظار پرداخت (سبد خريد)"
        if self.status == "paid":
            return "پرداخت شده"
        if self.status == "sent":
            return "ارسال شده"
        if self.status == "rejected":
            return "رد شده"
