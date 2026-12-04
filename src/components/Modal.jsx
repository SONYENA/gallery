function Modal({ title, desc, children }) {
  return (
    <div className="modal-bg">
      <div className="modal">
        <h3>{title}</h3>
        {desc && <p className="ex-meta">{desc}</p>}
        <div className="modal-actions">{children}</div>
      </div>
    </div>
  )
}

export default Modal
